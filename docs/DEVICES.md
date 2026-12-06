# Opening the website on Mac, iPhone and iPad (safe local release)

The site runs **on your Mac** and is shared only with devices on **your home Wi-Fi**. Nothing is published to the
internet, nothing is paid for, and only synthetic (demo) profiles exist until privacy clearance.

## 1. Mac: first time only

Open **Terminal** and run:

```
cd ~/Developer/intelligent-learning-platform
git pull
conda activate ilp        # the Python environment set up earlier
bash scripts/setup.sh     # installs nothing new if already set up; creates the database and demo family
```

## 2. Mac: start the site (every time)

```
cd ~/Developer/intelligent-learning-platform
conda activate ilp
bash scripts/run_lan.sh
```

The window prints two addresses, for example:

```
  On this Mac:            http://localhost:8000
  On iPhone / iPad:       http://192.168.1.23:8000   (same Wi-Fi)
                     or   http://Ehabs-MacBook.local:8000
```

- On the Mac, open **http://localhost:8000** in Safari or Chrome.
- If macOS asks "Do you want the application python to accept incoming network connections?", choose **Allow**
  (needed for the iPhone/iPad; it applies to your local network).
- Keep the Terminal window open while the children are using it. Stop the site with **Ctrl+C**.
- Keep the Mac awake while in use (System Settings > Lock Screen, or run `caffeinate -d` in a second Terminal tab).
- Each start makes a safety backup of all learning records in `data/backups/` (newest 14 kept).

Mac-only use without the iPhone/iPad: `bash scripts/run.sh` (development mode, also fine).

## 3. iPhone and iPad

1. Connect the iPhone/iPad to the **same Wi-Fi** as the Mac.
2. Open **Safari** and type the address the Mac printed, e.g. `http://192.168.1.23:8000`
   (or the `.local` name). Type `http://`, not `https://`.
3. Sign in as the parent (demo password `demo-family-2026`), then choose a child to start their session.
4. Optional: tap **Share > Add to Home Screen** to get an app-like icon.

If the page does not load: check both devices are on the same Wi-Fi (not a guest network), that the Mac window is
still running, and that you allowed incoming connections. Some routers isolate devices ("client isolation"); then use
the Mac directly.

## 4. Arabic Read-to-Me voices (all devices)

Read-to-Me uses the device's own built-in voice (output only; the site never uses the microphone).

- **Mac:** System Settings > Accessibility > Spoken Content > System voice > Manage Voices > Arabic > download
  **Majed** (or another Arabic voice).
- **iPhone / iPad:** Settings > Accessibility > Spoken Content > Voices > Arabic > download **Maged** (Enhanced if
  offered). If there is no sound, turn off Silent mode and raise the volume.
- **Windows:** Settings > Time & language > Speech > Manage voices > Add voices > Arabic. Avoid "online" voices in
  Edge/Chrome if you want lesson text to stay on the device.
- Device voices differ in how well they pronounce harakat. Use the **Voice check** page in the Arabic academy to
  hear whether your device's voice reads vowelled words correctly.

## 5. Windows laptop

```
git clone https://github.com/eeb2282/intelligent-learning-platform.git
cd intelligent-learning-platform
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File scripts\run.ps1
```
Then open http://localhost:8000.

## 6. Safety notes

- Use only on your private home Wi-Fi. Do not use on public or shared networks.
- Anyone on your home Wi-Fi who knows the address still needs the parent password to see anything.
- The demo data is synthetic. Do not enter real children's details until the privacy and security review is done.
