<div align="center">

# 🕳️ DUNKLE MATERIE

**`> ONE FAKE EXPLORER. TWO C2 DOMAINS. ONE BLACKMATTER INFECTION.`**

![type](https://img.shields.io/badge/type-hands--on%20lab-9d4edd?style=for-the-badge&labelColor=000000)
![role](https://img.shields.io/badge/role-incident%20responder-9d4edd?style=for-the-badge&labelColor=000000)
![tools](https://img.shields.io/badge/tools-ProcDOT%20%7C%20Procmon%20%7C%20WinDump-9d4edd?style=for-the-badge&labelColor=000000)
![status](https://img.shields.io/badge/status-BlackMatter-9d4edd?style=for-the-badge&labelColor=000000)

</div>

---

## `$ whoami`

Write-up of the TryHackMe room **Dunkle Materie**, a ransomware investigation with **ProcDOT**. The firewall alerted the SOC that a machine in the Sales department, which stores customer data, contacted malicious domains. The data sent to those domains contained suspicious base64 strings. The Incident Response team pulled the Process Monitor log and the network traffic from the host. On the machine they saw the wallpaper and the ransom note, so it was a ransomware attack. The task is to find more evidence of compromise and to identify the ransomware.

**Difficulty:** easy to medium, about 45 minutes. **Machine:** Windows lab machine with ProcDOT 1.22.57 and WinDump for Npcap.

Nothing is hidden in this write-up. All 10 answers are listed in full, and the ones I am not fully sure about are marked.

## `$ cat chain.txt`

| Stage | What happened |
|-------|---------------|
| Masquerading | A binary called **`exploreer.exe`** (extra "e") runs from `c:\users\sales\appdata\local\temp\` |
| C2 | The process talks to **`mojobiden.com`** and **`paymenthacks.com`** |
| Exfiltration | Encrypted data leaves as an HTTP **POST** with long base64 looking parameters |
| Blocking | **Cisco Umbrella** answers for the blocked domain |
| Impact | The wallpaper is replaced with `c:\programdata\ley9kpi9r.bmp` and drive `Z:` is mounted |
| Attribution | The IOCs match **BlackMatter** |

## 📑 Table of contents

- [📂 1. The evidence](#-1-the-evidence)
- [📥 2. Loading the logs into ProcDOT](#-2-loading-the-logs-into-procdot)
- [🎯 3. Choosing the launcher process](#-3-choosing-the-launcher-process)
- [📍 4. Where the ransomware was executed](#-4-where-the-ransomware-was-executed)
- [📡 5. C2 domains, IPs, wallpaper and mounted drive](#-5-c2-domains-ips-wallpaper-and-mounted-drive)
- [🔎 6. User-agent and the blocking service](#-6-user-agent-and-the-blocking-service)
- [🧬 7. Identifying the ransomware](#-7-identifying-the-ransomware)
- [✅ Final answers](#-final-answers)
- [⚠️ Answers I am not fully sure about](#-answers-i-am-not-fully-sure-about)
- [🧾 Indicators of compromise](#-indicators-of-compromise)
- [🧭 MITRE ATT&CK mapping](#-mitre-attck-mapping)
- [💡 Takeaways](#-takeaways)

---

## 📂 1. The evidence

On the desktop there are two folders: `procdot_1_22_57_windows` and `Analysis Files`.

![Desktop](images/01_desktop.png)

`Analysis Files` contains the evidence:

- `Logfile.CSV`: the Process Monitor log
- `traffic.pcap`: the network capture

![Analysis Files](images/02_analysis_files.png)

ProcDOT is in `procdot_1_22_57_windows\win64`.

![ProcDOT folder](images/03_procdot_folder.png)

## 📥 2. Loading the logs into ProcDOT

Start `procdot.exe`. The window is empty at first.

![ProcDOT empty](images/04_procdot_empty.png)

Load the Process Monitor log into the Procmon field and the capture into the Windump field:

- Procmon: `C:\Users\Administrator\Desktop\Analysis Files\Logfile.CSV`
- Windump: `C:\Users\Administrator\Desktop\Analysis Files\traffic.pcap`

![Logs loaded](images/05_logs_loaded.png)

Pressing **Refresh** without choosing a launcher only draws the network side. The graph shows a group called "Only in PCAP" with hosts such as Microsoft, Azure and MSN. No process is drawn.

![Only in PCAP](images/06_pcap_only_graph.png)

## 🎯 3. Choosing the launcher process

ProcDOT needs a first relevant process (the launcher) to draw the process tree. The `...` button next to **Launcher** lists every process in the Procmon log. Most entries are normal Windows processes (`WpcTok.exe`, `Conhost.exe`, `DllHost.exe`, `svchost.exe` and so on).

![Launcher list](images/07_launcher_process_list.png)

Two entries stand out: **`exploreer.exe`**, written with an extra "e". The real Windows process is `explorer.exe`. Searching for `explor` in the list shows both:

| PID | Process name |
|-----|--------------|
| 8644 | `exploreer.exe` |
| 7128 | `exploreer.exe` |
| 6876 | `explorer.exe` (the real one, greyed out) |

![exploreer.exe processes](images/08_exploreer_processes.png)

I selected PID `7128` as the launcher.

![Launcher selected](images/09_launcher_selected.png)

After **Refresh** the full process graph is drawn.

![Full graph](images/10_full_graph.png)

## 📍 4. Where the ransomware was executed

The red file node connected to the process shows the path of the executable:

```
c:\users\sales\appdata\local\temp\exploreer.exe
```

It sits in the Temp folder of the user `sales` and imitates `explorer.exe`.

![Executable path](images/11_executable_path.png)

## 📡 5. C2 domains, IPs, wallpaper and mounted drive

Zooming in on the process `exploreer.exe` (PID 7128) shows its network connections and registry activity:

- `mojobiden.com` with IP `146.112.61.108`
- `paymenthacks.com` with IP `206.188.197.206`
- `www.cisco.com` with IP `23.204.14.115` is normal traffic and is not part of the answer
- a thread that touches `HKCU\Control Panel\Desktop\Wallpaper` and `WallpaperStyle`
- a thread that touches `HKLM\SYSTEM\MountedDevices\DosDevices\Z:`

![C2 domains, wallpaper and mounted drive](images/12_c2_domains_wallpaper_drive.png)

The red file node linked to the Wallpaper key is the bitmap the ransomware set as the desktop background:

```
c:\programdata\ley9kpi9r.bmp
```

![Wallpaper bitmap](images/13_wallpaper_bmp.png)

## 🔎 6. User-agent and the blocking service

ProcDOT cannot show HTTP headers, so I read the capture with **WinDump** from the Npcap folder. First a Command Prompt in `WinDump-for-Npcap-0.3`:

![WinDump command prompt](images/14_windump_cmd.png)

List every User-Agent in the capture:

```
x64\WinDump.exe -nn -A -r "C:\Users\Administrator\Desktop\Analysis Files\traffic.pcap" | findstr /i "User-Agent"
```

Most are normal (Google Chrome 92, Microsoft Edge 92, Microsoft-WNS, Microsoft-CryptoAPI, Microsoft BITS). Two things are unusual: a bare `User-Agent: Firefox/89.0` line, and a custom `X-User-Agent: redsonic` header that appears in groups.

![User agents](images/15_user_agents.png)

Then filter for POST requests, `redsonic` and `umbrella`:

```
x64\WinDump.exe -nn -A -r "C:\Users\Administrator\Desktop\Analysis Files\traffic.pcap" | findstr /i "POST redsonic umbrella" > "%USERPROFILE%\Desktop\out.txt"
```

```
more "%USERPROFILE%\Desktop\out.txt"
```

The output shows:

- many `X-User-Agent: redsonic` lines
- Cisco Umbrella certificates (`Cisco Umbrella Root CA`, `Cisco Umbrella Primary SubCA`)
- a `POST /?gAAyj3aK=...&rGE=...&...` request with long base64 looking parameters, which is the data sent to the C2
- `Server: Cisco Umbrella`, which shows that Cisco Umbrella answered for the blocked domain

![POST and Cisco Umbrella](images/16_post_umbrella.png)

## 🧬 7. Identifying the ransomware

The IOCs are:

- C2 domains `mojobiden.com` and `paymenthacks.com`
- HTTP POST with encrypted data to those domains
- wallpaper set from a random `.bmp` in `C:\ProgramData`
- a mounted volume (drive `Z:`)

Group-IB's analysis of BlackMatter lists the same behavior: encrypted information is sent by HTTP POST to `https://paymenthacks.com`, `http://paymenthacks.com`, `https://mojobiden.com` and `http://mojobiden.com`. Other reports list the same two domains as BlackMatter C2 (Cyble, Cloudsek, BlackBerry). The ransomware is **BlackMatter**, the group that claims to be the successor of DarkSide and REvil.

---

## ✅ Final answers

| # | Question | Answer |
|---|----------|--------|
| 1 | Provide the two PIDs spawned from the malicious executable. (In the order as they appear in the analysis tool) | `8644,7128` |
| 2 | Provide the full path where the ransomware initially got executed? | `c:\users\sales\appdata\local\temp\exploreer.exe` |
| 3 | What are the two C2 domains? (no space in the answer) | `mojobiden.com,paymenthacks.com` |
| 4 | What are the IPs of the malicious domains? (no space in the answer) | `146.112.61.108,206.188.197.206` |
| 5 | Provide the user-agent used to transfer the encrypted data to the C2 channel. | `Firefox/89.0` (see the notes below) |
| 6 | Provide the cloud security service that blocked the malicious domain. | `Cisco Umbrella` |
| 7 | Provide the name of the bitmap that the ransomware set up as a desktop wallpaper. | `ley9kpi9r.bmp` |
| 8 | Find the PID of the process which attempted to change the background wallpaper. | `7128` |
| 9 | Provide the registry key path to the mounted drive, including the drive letter. | `HKLM\SYSTEM\MountedDevices\DosDevices\Z:` |
| 10 | Provide the name of the ransomware used in the attack. (external research required) | `BlackMatter` |

## ⚠️ Answers I am not fully sure about

- **Question 5:** the capture has a custom `X-User-Agent: redsonic` header, but the room rejected `redsonic` as the answer. The bare `User-Agent: Firefox/89.0` line is the other unusual value, and Varonis lists `Firefox/89.0` as a user-agent impersonated by BlackMatter. I have not matched it to the exact POST packet.
- **Questions 1 and 8:** the PID order comes from the ProcDOT process list (8644 first, 7128 second). The graph was drawn from 7128, and the wallpaper thread belongs to 7128. If question 1 is rejected, try the opposite order or a space instead of the comma.
- **Question 7:** the first character of the bitmap name is a lowercase `l` in the graph font. It may also be a capital `I`.
- **Question 10:** the room rejected the first attempt for the ransomware name even though the Group-IB report matches the evidence. Try different capitalization (`BlackMatter`, `Blackmatter`).

## 🧾 Indicators of compromise

| Type | Value |
|------|-------|
| File path | `c:\users\sales\appdata\local\temp\exploreer.exe` |
| Process names / PIDs | `exploreer.exe` (8644, 7128) |
| Wallpaper bitmap | `c:\programdata\ley9kpi9r.bmp` |
| C2 domain | `mojobiden.com` (`146.112.61.108`) |
| C2 domain | `paymenthacks.com` (`206.188.197.206`) |
| Registry | `HKCU\Control Panel\Desktop\Wallpaper`, `WallpaperStyle` |
| Registry | `HKLM\SYSTEM\MountedDevices\DosDevices\Z:` |
| HTTP | POST to `/?gAAyj3aK=...` with base64 looking parameters |
| HTTP header | `X-User-Agent: redsonic`, `User-Agent: Firefox/89.0` |

## 🧭 MITRE ATT&CK mapping

| Technique | ID | Evidence |
|-----------|----|----------|
| Masquerading: match legitimate name | T1036.005 | `exploreer.exe` in a user Temp folder |
| Application layer protocol: web | T1071.001 | HTTP/HTTPS to the two C2 domains |
| Exfiltration over C2 channel | T1041 | POST with encrypted base64 data |
| Defacement: internal | T1491.001 | wallpaper changed to a ransom bitmap |
| Data encrypted for impact | T1486 | ransomware, ransom note on the host |

## 💡 Takeaways

- **Look for near-miss names.** `exploreer.exe` next to the real `explorer.exe` is easy to miss, and the path (`AppData\Local\Temp`) gives it away.
- **Use two tools.** ProcDOT joins the process, registry and network view, but it cannot show HTTP headers. WinDump on the same capture filled that gap.
- **Block at DNS.** Cisco Umbrella answered for the blocked domains, but the host still sent encrypted data. Alert on the attempt, not only on the block.
- **Registry writes to the wallpaper keys** from a process in Temp are a strong ransomware signal.
- **Pivot from IOCs to reports.** The two domains were enough to match public BlackMatter analyses.

---

<div align="center">

**exploitcartel ⚡ trace the chain, break the cycle**

</div>
