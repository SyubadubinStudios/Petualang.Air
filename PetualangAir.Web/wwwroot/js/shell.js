// Host bridge for the WebAssembly build. Inside Electron, preload.cjs provides window.petualangHost
// (real save files and window control); on Android, MainActivity provides window.petualangAndroid.
// In a plain browser the same calls fall back to web APIs.
window.petualangShell = (() => {
    const android = window.petualangAndroid;
    const host = window.petualangHost ?? (android ? {
        platform: 'android',
        readSave: name => android.readSave(name),
        writeSave: (name, text) => android.writeSave(name, text),
        quit: () => android.quit(),
        toggleFullscreen: () => android.toggleFullscreen()
    } : undefined);
    const key = name => `petualang-air:${name}`;
    const editions = { linux: 'LINUX EDITION', darwin: 'MACOS EDITION', win32: 'WINDOWS EDITION', android: 'ANDROID EDITION' };
    if (host?.platform === 'android') document.documentElement.classList.add('touch-mode');
    return {
        edition: () => host ? editions[host.platform] ?? 'DESKTOP EDITION' : 'WEB EDITION',
        readSave: name => host ? host.readSave(name) : localStorage.getItem(key(name)),
        writeSave: (name, text) => {
            try {
                if (host) return host.writeSave(name, text);
                localStorage.setItem(key(name), text);
                return true;
            } catch (error) { console.error('writeSave', error); return false; }
        },
        quit: () => host ? host.quit() : window.close(),
        toggleFullscreen: () => {
            if (host) host.toggleFullscreen();
            else if (document.fullscreenElement) document.exitFullscreen();
            else document.documentElement.requestFullscreen();
        },
        // Graphics preset for a brand-new save. Desktop keeps the C# default (high). Android picks by GPU:
        // the High preset runs near 14 FPS on entry-level Mali-G51 tablets, Low near 33 FPS.
        defaultQuality: () => {
            if (host?.platform !== 'android') return null;
            try {
                const gl = document.createElement('canvas').getContext('webgl2');
                const info = gl?.getExtension('WEBGL_debug_renderer_info');
                const gpu = info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : '';
                gl?.getExtension('WEBGL_lose_context')?.loseContext();
                return /Adreno \(TM\) (6[4-9]\d|[7-9]\d\d)|Mali-G(7[1-9]|[6-9]\d\d)|Immortalis|Xclipse/i.test(gpu) ? 'medium' : 'low';
            } catch { return 'low'; }
        },
        // Makeup gain for the soundtrack mix. Tablet and phone speakers need about +9.5 dB to be heard
        // at the default volume; audio.js adds a limiter whenever this is above 1.
        audioBoost: () => host?.platform === 'android' ? 3 : 1,
        // Master volume for a brand-new save (null keeps the C# default of 35%).
        defaultVolume: () => host?.platform === 'android' ? .7 : null,
        // Android back button: leave the app from the title screen, otherwise behave like Escape
        // (open the pause menu, or close the open one). Returns 'none' when the host should go to background.
        back: () => {
            if (!document.querySelector('.dialog') && !document.querySelector('#petualang-canvas')) return 'none';
            if (document.querySelector('.main-menu')) return 'none';
            window.dispatchEvent(new KeyboardEvent('keydown', { code: 'Escape', key: 'Escape', bubbles: true }));
            return 'handled';
        }
    };
})();
