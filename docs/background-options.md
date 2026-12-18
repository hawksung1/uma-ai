# Running the game without taking over the user's PC

Constraint (docs/knowledge/input-notes.md): the Kakao PC client is elevated, reads the **real cursor** and ignores
posted window messages. Capture is already solved in the background (Windows Graphics Capture); *input* is the problem.
Any option must give the game its own cursor/desktop.

Status of evidence: items marked (untested) are reasoning from docs, not verified with this game.

## Options

| Option | Own cursor? | Verdict |
|---|---|---|
| Windows Sandbox | Yes (guest) | Feasible, untested. Whole stack runs *inside* the guest. Has a virtual GPU ([MS docs](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/)), but only 1 instance, Pro/Enterprise only, state is wiped on close (re-login every run), guest window must stay open; VM detection by the client unknown. |
| Hyper-V VM | Yes (guest) | Weak. GPU-P is documented for Windows Server 2025 hosts with server GPUs; Win11 Pro hosts are not supported ([MS](https://learn.microsoft.com/en-in/WINDOWS-SERVER/virtualization/hyper-v/plan/plan-for-gpu-acceleration-in-windows-server), [summary](https://www.itechguides.com/hyper-v-gpu-p-what-works-on-windows-server-2025-and-why-windows-11-pro-doesnt/)). DDA gives a whole GPU to the VM (needs a 2nd GPU). Otherwise software rendering: slow Unity. |
| Second user session / virtual desktop | No | Rejected. Win+Tab virtual desktops share one session and one cursor. A second session only shows on the console one at a time, and concurrent sessions on client Windows are not licensed. |
| Spare machine (old laptop/mini PC) | Yes | Works today with the current code, no VM/emulator detection risk. Cost: hardware, a monitor or HDMI dummy plug (RDP/disconnected sessions break GPU rendering - untested). |
| Android emulator (MuMu/BlueStacks) + ADB | Yes: `adb shell input tap` | Best fit, if the Kakao Android build runs. Input and screenshots go over ADB, no cursor, no elevation, window can be covered. Emulator versions of the game are advertised by emulator vendors ([MuMu](https://www.mumuplayer.com/kr/blog/umamusume-pretty-derby-mejiro-dover.html), [BlueStacks KR](https://www.bluestacks.com/ko/blog/game-guides/pretty-derby/how-to-play-pd-on-pc-mac-ko.html)), but not verified for the Kakao client/login or for emulator detection. |

## ToS / ban risk (applies to every option)
- Kakao Games' official-cafe notice for this game bans "all abnormal acts" under the terms and operating policy, including connecting with an altered client, with service restriction and legal liability ([notice](https://m.cafe.daum.net/umamusume-kor/Z4os/223)). It does not name macros or emulators; the full Kakao Games terms page could not be fetched, so read the current 운영정책 yourself.
- Kakao Games actively mass-bans macro/bot accounts in other titles (e.g. 7,920 permanent bans in one round for another game, [Newsway](https://newsway.co.kr/news/view?ud=2026103014315485852)).
- Screen-reading + synthetic input without touching the client is the lowest-footprint design, but it is still automation and may be actionable. Emulators add a second signal (emulator detection). Use a throwaway/low-value account first; never run paid actions (safety.Guard blocks them).

## Recommendation: Android emulator + ADB; fallback spare PC
1. Install MuMu Player (or BlueStacks), Android 9+, resolution 720x1280 portrait, 240 dpi. Enable ADB (MuMu: Settings > Other > ADB; port 16384, or 5555 for BlueStacks).
2. Install the Kakao Games Umamusume APK via Play Store in the emulator, log in on a test account, and confirm it launches (go/no-go gate; stop here if it refuses to start or flags the emulator).
3. `adb connect 127.0.0.1:16384`; verify `adb exec-out screencap -p > shots/a.png` and `adb shell input tap 360 640`.
4. Add `AdbCapture` (implements `Capture`, PNG from screencap) and `AdbController` (implements `Controller`, `input tap`) in uma_ai/ (interfaces already in capture.py/controller.py; see docs/architecture.md). Layout stays normalized; set `client_size` to the emulator resolution.
5. Recalibrate configs/layout for the emulator screenshots, run dry-run, then `--live`.
If step 2 fails: put the existing PC stack (WGC + bridge) on a spare machine with a real/dummy monitor.
