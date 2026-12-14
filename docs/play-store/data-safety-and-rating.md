# Play Console declarations

Answers for the **App content** forms, matching the code as of version 1.2.0. If the game later adds networking, analytics, ads, or purchases, revise them before the next release.

## Data safety

| Question | Answer | Why |
| --- | --- | --- |
| Does your app collect or share any of the required user data types? | **No** | The manifest requests no permissions (not even `INTERNET`). Saves stay in the app's private storage (`files/PetualangAir/`). |
| Is all of the user data collected by your app encrypted in transit? | Not applicable | Nothing is transmitted. |
| Do you provide a way for users to request that their data is deleted? | Not applicable | No data is collected; uninstalling or *Clear storage* removes the save. |

Android Auto Backup of the save file (`data_extraction_rules.xml`) is a system feature, not collection by the developer, so it is not declared.

## Other declarations

| Form | Answer |
| --- | --- |
| Privacy policy | URL of the published `privacy-policy.html` (see README) |
| Ads | **No**, the app does not contain ads |
| App access | All functionality is available without login or special access |
| Government app | No |
| Financial features | None |
| Health | No |
| News app | No |
| Target audience | See README (decision for the publisher) |

## Content rating (IARC questionnaire)

Category: **Game**.

| Topic | Answer | Notes |
| --- | --- | --- |
| Violence | No | Rocks, logs, crocodiles, and storm waves damage the raft; no characters are hurt and there is no blood or killing. A rescue crew brings the raft back. |
| Fear / horror | No | Fog and night in the peat swamp are atmospheric, not frightening. |
| Sexuality / nudity | No | |
| Language | No | |
| Controlled substances | No | The only drinks are coconut water (*es kelapa*) and coffee (*kopi tubruk*). |
| Gambling / simulated gambling | No | Coins are earned in game; nothing can be bought with real money. |
| User interaction / sharing content / chat | No | Single player, offline. |
| Shares the user's location | No | |
| Digital purchases | No | |
| Unrestricted internet access | No | Everything is bundled in the APK and the game loads nothing from the internet. |

Expected result: **IARC 3+ / PEGI 3 / ESRB Everyone / Semua Umur (IARC Indonesia: SU)**.
