import java.util.Properties
import javax.inject.Inject

plugins {
    id("com.android.application")
}

// The Android build packages the same Blazor WebAssembly publish output as the Electron host.
// Version numbers come from PetualangAir.Web.csproj so every platform ships the same release;
// CI passes -Ppetualang.version=<tag version>, as it does -p:Version for the desktop builds.
val repoRoot: File = rootProject.projectDir.parentFile
val webProject = repoRoot.resolve("PetualangAir.Web/PetualangAir.Web.csproj")
val appVersion: String = (findProperty("petualang.version") as String?)
    ?: Regex("<Version>([0-9]+\\.[0-9]+\\.[0-9]+)</Version>").find(webProject.readText())?.groupValues?.get(1)
    ?: error("Version not found in ${webProject.name}")
check(Regex("[0-9]+\\.[0-9]+\\.[0-9]+").matches(appVersion)) { "petualang.version must be MAJOR.MINOR.PATCH, got $appVersion" }
val (major, minor, patch) = appVersion.split('.').map { it.toInt() }
// Play needs a strictly increasing versionCode; -Ppetualang.versionCode=... overrides it for re-uploads of one version.
val appVersionCode = (findProperty("petualang.versionCode") as String?)?.toInt() ?: (major * 10000 + minor * 100 + patch)

// Upload key: keystore.properties next to this project (gitignored) or PETUALANG_* environment variables (CI).
val signing = Properties().apply {
    val file = rootProject.file("keystore.properties")
    if (file.exists()) file.inputStream().use { load(it) }
    System.getenv("PETUALANG_KEYSTORE")?.let { setProperty("storeFile", it) }
    System.getenv("PETUALANG_KEYSTORE_PASSWORD")?.let { setProperty("storePassword", it) }
    System.getenv("PETUALANG_KEY_ALIAS")?.let { setProperty("keyAlias", it) }
    System.getenv("PETUALANG_KEY_PASSWORD")?.let { setProperty("keyPassword", it) }
}
val hasUploadKey = listOf("storeFile", "storePassword", "keyAlias", "keyPassword").all { !signing.getProperty(it).isNullOrBlank() }

/** Publishes PetualangAir.Web and stages its wwwroot as APK assets (assets/wwwroot/...). */
abstract class PublishWebAssets : DefaultTask() {
    @get:InputFiles @get:PathSensitive(PathSensitivity.RELATIVE) abstract val sources: ConfigurableFileCollection
    @get:Input abstract val projectPath: Property<String>
    @get:Input abstract val version: Property<String>
    @get:OutputDirectory abstract val outputDir: DirectoryProperty
    @get:Inject abstract val exec: ExecOperations
    @get:Inject abstract val fs: FileSystemOperations

    @TaskAction
    fun publish() {
        val staging = temporaryDir.resolve("publish")
        fs.delete { delete(staging) }
        exec.exec { commandLine("dotnet", "publish", projectPath.get(), "-c", "Release", "-o", staging.absolutePath, "--nologo", "-p:Version=${version.get()}") }
        val wwwroot = staging.resolve("wwwroot")
        check(wwwroot.resolve("_framework/blazor.webassembly.js").exists()) { "dotnet publish did not produce _framework/blazor.webassembly.js" }
        check(wwwroot.resolve("js/petualangEngine.js").exists()) { "Shared engine assets were not copied into the publish output" }
        fs.sync {
            from(wwwroot) { exclude("**/*.br", "**/*.gz", "**/*.blend", "**/*.blend1") }
            into(outputDir.dir("wwwroot"))
        }
    }
}

val publishWebAssets = tasks.register<PublishWebAssets>("publishWebAssets") {
    projectPath.set(webProject.absolutePath)
    version.set(appVersion)
    sources.from(fileTree(repoRoot.resolve("PetualangAir.Web")) { exclude("bin/**", "obj/**") })
    sources.from(fileTree(repoRoot.resolve("PetualangAir.Wpf")) { include("Components/**", "Services/**", "wwwroot/**"); exclude("**/*.blend*") })
    outputDir.set(layout.buildDirectory.dir("generated/webAssets"))
}

android {
    namespace = "studio.syubadubin.petualangair"
    compileSdk = 36

    defaultConfig {
        applicationId = "studio.syubadubin.petualangair"
        minSdk = 26
        targetSdk = 36
        versionCode = appVersionCode
        versionName = appVersion
    }

    signingConfigs {
        if (hasUploadKey) create("upload") {
            storeFile = file(signing.getProperty("storeFile"))
            storePassword = signing.getProperty("storePassword")
            keyAlias = signing.getProperty("keyAlias")
            keyPassword = signing.getProperty("keyPassword")
        }
    }

    buildTypes {
        debug {
            applicationIdSuffix = ".debug"
            versionNameSuffix = "-debug"
        }
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            if (hasUploadKey) signingConfig = signingConfigs.getByName("upload")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    androidResources {
        // WebAssembly and GLB are already dense; storing them uncompressed lets WebView stream them directly.
        noCompress += listOf("wasm", "glb", "ogg", "dat")
        // aapt's default pattern skips directories starting with "_", which would drop Blazor's _framework.
        ignoreAssetsPattern = "!.svn:!.git:!.ds_store:!*.scc:!CVS:!thumbs.db:!picasa.ini:!*~"
    }

    lint {
        abortOnError = true
        checkReleaseBuilds = true
        // aapt2 resolves the adaptive icon only from mipmap-anydpi-v26, even with minSdk 26.
        disable += "ObsoleteSdkInt"
    }
}

androidComponents {
    onVariants { variant ->
        variant.sources.assets?.addGeneratedSourceDirectory(publishWebAssets, PublishWebAssets::outputDir)
    }
}

dependencies {
    implementation("androidx.activity:activity:1.12.4")
    implementation("androidx.webkit:webkit:1.17.1")
}
