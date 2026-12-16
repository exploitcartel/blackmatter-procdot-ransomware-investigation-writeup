<div align="center">

<img src="assets/banner.svg" alt="Dunkle Materie: an isometric 3D stack with process cubes on it and a red cube sending data to two C2 domains" width="100%"/>

<br/>

![type](https://img.shields.io/badge/type-ransomware%20investigation-a78bfa?style=for-the-badge&labelColor=0b0a1a)
![tools](https://img.shields.io/badge/tools-ProcDOT%20%7C%20Procmon%20%7C%20WinDump-22d3ee?style=for-the-badge&labelColor=0b0a1a)
![verdict](https://img.shields.io/badge/verdict-BlackMatter-f43f5e?style=for-the-badge&labelColor=0b0a1a)
![answers](https://img.shields.io/badge/answers-10%2F10-34d399?style=for-the-badge&labelColor=0b0a1a)

</div>

---

> [!IMPORTANT]
> **The finding in one line:** a binary called `exploreer.exe` (extra "e") ran from `c:\users\sales\appdata\local\temp\`, talked to `mojobiden.com` and `paymenthacks.com`, sent encrypted data out with an HTTP POST, set `c:\programdata\ley9kpi9r.bmp` as the wallpaper and touched a mounted drive `Z:`. Those indicators match **BlackMatter**.

> Nothing is hidden in this write-up. Every answer is shown, every command is shown, and every claim points at the screenshot that proves it. The answers I am not fully sure about are marked in [their own section](#️-answers-i-am-not-fully-sure-about).

## 📋 Dossier at a glance

| | |
|---|---|
| **Room** | TryHackMe: Dunkle Materie |
| **Scenario** | The firewall alerted the SOC that a machine in the **Sales** department, which stores customer data, contacted malicious domains. The data sent there contained suspicious **base64** strings. The Incident Response team pulled the Process Monitor log and the network traffic from the host. On the machine they saw the wallpaper and the ransom note, so it was a ransomware attack |
| **Task** | Find more evidence of compromise and identify the ransomware |
| **Evidence** | `Logfile.CSV` (Process Monitor log) and `traffic.pcap` (network capture) |
| **Tools** | ProcDOT 1.22.57, WinDump for Npcap 0.3 |
| **Machine** | Windows lab machine, difficulty easy to medium, about 45 minutes |
| **Result** | Process, path, C2 domains and IPs, wallpaper, registry key, user-agent and blocking service found, ransomware identified as BlackMatter |

## 🧭 Contents

1. [The attack in one picture](#1-the-attack-in-one-picture)
2. [The evidence](#2-the-evidence)
3. [Loading the logs into ProcDOT](#3-loading-the-logs-into-procdot)
4. [Choosing the launcher process](#4-choosing-the-launcher-process)
5. [Where the ransomware was executed](#5-where-the-ransomware-was-executed)
6. [C2 domains, IPs, wallpaper and mounted drive](#6-c2-domains-ips-wallpaper-and-mounted-drive)
7. [User-agent and the blocking service](#7-user-agent-and-the-blocking-service)
8. [Identifying the ransomware](#8-identifying-the-ransomware)
9. [Final answers](#9-final-answers)
10. Answers I am not fully sure about
11. Re-running the checks
12. Indicators of compromise
13. MITRE ATT&CK mapping
14. Takeaways

---

## 1. The attack in one picture

<div align="center">
<img src="assets/attack-chain.svg" alt="Isometric 3D map of the Sales machine: a red exploreer.exe cube next to the real explorer.exe cube, a wallpaper cube, a drive Z cube, a Cisco Umbrella wall and two dashed C2 cubes" width="92%"/>
</div>

| Stage | What happened | Proof |
|-------|---------------|-------|
| Masquerading | `exploreer.exe` (PIDs `8644` and `7128`) runs from the Temp folder of user `sales`, next to the real `explorer.exe` (PID `6876`) | Figures 7, 8 and 11 |
| C2 | The process connects to `mojobiden.com` and `paymenthacks.com` | Figure 12 |
| Exfiltration | A `POST /?gAAyj3aK=...` with long base64 looking parameters leaves the host | Figure 16 |
| Blocking | `Server: Cisco Umbrella` answers for the blocked domain | Figure 16 |
| Impact | The wallpaper is replaced with `ley9kpi9r.bmp` and drive `Z:` is mounted | Figures 12 and 13 |

## 2. The evidence

On the desktop there are two folders: `procdot_1_22_57_windows` (the tool) and `Analysis Files` (the evidence).

![Desktop with a Recycle Bin and two folders, procdot_1_22_57_windows and Analysis Files](images/01_desktop.png)

> **Figure 1.** The starting point. Nothing is opened yet. The two folders are the whole job: one tool, one set of evidence.

`Analysis Files` holds the two pieces of evidence the Incident Response team pulled from the host:

- `Logfile.CSV`: the **Process Monitor** log. It records every process, file, registry and network event on the machine.
- `traffic.pcap`: the **network capture** from the same machine.

![Analysis Files folder showing Logfile.CSV and traffic.pcap](images/02_analysis_files.png)

> **Figure 2.** Two files, two views of the same incident. The log says *which process did what on the host*, the capture says *what crossed the network*. ProcDOT joins them.

ProcDOT is in `procdot_1_22_57_windows\win64`, next to its `plugins` folder and the `procmon2dot` helper.

![win64 folder with plugins, procdot and procmon2dot](images/03_procdot_folder.png)

> **Figure 3.** The executable to start is `procdot.exe`. The folder date (8/16/2021) is the tool's build date, not the incident date.

## 3. Loading the logs into ProcDOT

Start `procdot.exe`. The window is empty at first.

![ProcDOT started with nothing loaded](images/04_procdot_empty.png)

> **Figure 4.** An empty ProcDOT. Two input fields (Procmon and Windump) and a Launcher field are waiting to be filled.

Load the Process Monitor log into the **Procmon** field and the capture into the **Windump** field:

- Procmon: `C:\Users\Administrator\Desktop\Analysis Files\Logfile.CSV`
- Windump: `C:\Users\Administrator\Desktop\Analysis Files\traffic.pcap`

![ProcDOT with the Procmon and Windump fields filled](images/05_logs_loaded.png)

> **Figure 5.** Both evidence files are loaded. ProcDOT is a CERT.at tool, and the project file is the default one (`default.pd`) in the Administrator profile.

Pressing **Refresh** without choosing a launcher only draws the network side. The graph shows one group called "Only in PCAP" with hosts such as Microsoft, Azure and MSN. No process is drawn.

![ProcDOT graph with only network hosts in a grey Only in PCAP group](images/06_pcap_only_graph.png)

> **Figure 6.** This is what you get with no launcher: only hosts, no process. Everything here (`azureedge.net`, `msn.com`, `events.data.microsoft.com`, `office365.com` and so on) is ordinary Windows background traffic, so nothing in this view is suspicious yet. The next step is what turns it into a story.

## 4. Choosing the launcher process

ProcDOT needs a first relevant process (the **launcher**) to draw the process tree. The `...` button next to Launcher lists every process in the Procmon log. Most entries are normal Windows processes (`WpcTok.exe`, `Conhost.exe`, `DllHost.exe`, `svchost.exe`, `wpcmon.exe` and so on).

![The launcher process list with many Windows processes and exploreer.exe at PIDs 8644 and 7128](images/07_launcher_process_list.png)

> **Figure 7.** The whole process list of the log. Scan it for a name that is *almost* right. Two rows read `exploreer.exe`, with an extra "e": PID `8644` and PID `7128`.

Searching for `explor` in the list shows the three candidates side by side:

| PID | Process name |
|-----|--------------|
| 8644 | `exploreer.exe` |
| 7128 | `exploreer.exe` |
| 6876 | `explorer.exe` (the real one, greyed out) |

![Search box with explor typed, listing exploreer.exe 8644, exploreer.exe 7128 and a greyed explorer.exe 6876](images/08_exploreer_processes.png)

> **Figure 8.** The real `explorer.exe` is greyed out, while the two look-alikes can be selected. Two processes with a name that is one letter off the most trusted Windows process is the first strong sign of **masquerading**.

I selected PID `7128` as the launcher.

![Launcher field filled with the entry for exploreer.exe PID 7128, graph still showing only network hosts](images/09_launcher_selected.png)

> **Figure 9.** The Launcher field now points at `exploreer.exe` (PID 7128). The graph on screen is still the old one because **Refresh** has not been pressed yet.

After **Refresh** the full process graph is drawn.

![Zoomed out ProcDOT graph: a grey network group on top and a long vertical process tree with many red, green and black connections](images/10_full_graph.png)

> **Figure 10.** The same evidence as before, now with a process tree. Black diamonds are threads, yellow boxes are registry keys or files, blue ovals are remote hosts and red boxes are files the process wrote. The busy fans of red lines are processes touching many registry keys and files.

## 5. Where the ransomware was executed

The red file node connected to the process shows the path of the executable:

```
c:\users\sales\appdata\local\temp\exploreer.exe
```

![Red file node FILE:c:\users\sales\appdata\local\temp\exploreer.exe linked to InventoryApplicationFile registry keys](images/11_executable_path.png)

> **Figure 11.** The red node on the right is the executable. It sits in the **Temp** folder of the user `sales` and imitates `explorer.exe`. The yellow registry keys on the left are Windows application inventory entries (`InventoryApplicationFile`, with values such as `LowerCaseLongPath`, `Name`, `Publisher`, `Version` and `ProductName`) written for this binary. A legitimate `explorer.exe` lives in `C:\Windows`, never in a user's Temp folder.

## 6. C2 domains, IPs, wallpaper and mounted drive

Zooming in on the process `exploreer.exe` (PID 7128) shows its network connections and registry activity:

- `mojobiden.com` with IP `146.112.61.108`
- `paymenthacks.com` with IP `206.188.197.206`
- `www.cisco.com` with IP `23.204.14.115` is normal traffic and is not part of the answer
- a thread that touches `HKCU\Control Panel\Desktop\Wallpaper` and `WallpaperStyle`
- a thread that touches `HKLM\SYSTEM\MountedDevices\DosDevices\Z:`

![ProcDOT zoom on exploreer.exe PID 7128 with the two C2 domains, the Wallpaper and WallpaperStyle keys and the MountedDevices Z key](images/12_c2_domains_wallpaper_drive.png)

> **Figure 12.** The most useful screenshot of the investigation. On the left is the process (`[1] exploreer.exe PID 7128`). Each blue oval is a host it contacted: `mojobiden.com` (`146.112.61.108`) and `paymenthacks.com` (`206.188.197.206`), with the TCP ports on the edges (80 and 443). The black diamonds are its threads. One thread works with the **Wallpaper** and **WallpaperStyle** keys and also with `HKLM\SYSTEM\MountedDevices\DosDevices\Z:`. Ransomware changes the wallpaper to show its note and mounts volumes to reach more files to encrypt.

The red file node linked to the Wallpaper key is the bitmap the ransomware set as the desktop background:

```
c:\programdata\ley9kpi9r.bmp
```

![Red node FILE:c:\programdata\ley9kpi9r.bmp next to a thread and Internet Settings registry keys](images/13_wallpaper_bmp.png)

> **Figure 13.** The bitmap has a random name and sits in `C:\ProgramData`, a folder every user can write to and few people look in. A random file name plus a wallpaper change coming from a process in Temp is a classic ransomware behaviour.

## 7. User-agent and the blocking service

ProcDOT cannot show HTTP headers, so I read the capture with **WinDump** from the Npcap folder. First a Command Prompt in `WinDump-for-Npcap-0.3`:

![File Explorer in WinDump-for-Npcap-0.3 with x64 and x86 folders and an Administrator Command Prompt after the cd command](images/14_windump_cmd.png)

> **Figure 14.** The tool folder has an `x64` and an `x86` build. The Command Prompt is moved there with `cd` so that `x64\WinDump.exe` can be called with a short path.

List every User-Agent in the capture:

```
x64\WinDump.exe -nn -A -r "C:\Users\Administrator\Desktop\Analysis Files\traffic.pcap" | findstr /i "User-Agent"
```

Most are normal (Google Chrome 92, Microsoft Edge 92, Microsoft-WNS, Microsoft-CryptoAPI, Microsoft BITS). Two things are unusual: a bare `User-Agent: Firefox/89.0` line, and a custom `X-User-Agent: redsonic` header that appears in groups.

![WinDump output listing User-Agent lines: Chrome 92, Microsoft-WNS, Microsoft-CryptoAPI, Microsoft BITS, Edge 92 and repeated X-User-Agent redsonic lines](images/15_user_agents.png)

> **Figure 15.** The flags `-nn` (no name resolution), `-A` (print packets as ASCII) and `-r` (read a file) turn the pcap into text that `findstr` can filter. The repeated `Google Chrome/92.0.4515.159` and `Microsoft Edge/92.0.902.78` lines are browsing, and the Microsoft agents are Windows itself. The blocks of `X-User-Agent: redsonic` lines do not belong to any browser and stand out.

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

![WinDump filtered output with X-User-Agent redsonic lines, Cisco Umbrella certificate names, a long POST request with base64 parameters and two Server: Cisco Umbrella lines](images/16_post_umbrella.png)

> **Figure 16.** Three findings in one screen. At the top, the `redsonic` header repeated. In the middle, the `POST /?gAAyj3aK=9vYQ0N9cS&rGE=FqqxA&...` request whose parameters are long base64 looking blobs: this is the encrypted data leaving the host, the same kind of data the firewall flagged. At the bottom, two `Server: Cisco Umbrella` lines: the cloud security service that blocked the malicious domain answered instead of the attacker.

## 8. Identifying the ransomware

<div align="center">
<img src="assets/evidence-map.svg" alt="Isometric 3D map with two slabs, Logfile.CSV with ProcDOT and Procmon findings and traffic.pcap with WinDump findings, both pointing at a red BlackMatter cube" width="92%"/>
</div>

The IOCs are:

- C2 domains `mojobiden.com` and `paymenthacks.com`
- HTTP POST with encrypted data to those domains
- wallpaper set from a random `.bmp` in `C:\ProgramData`
- a mounted volume (drive `Z:`)

Group-IB's analysis of BlackMatter lists the same behavior: encrypted information is sent by HTTP POST to `https://paymenthacks.com`, `http://paymenthacks.com`, `https://mojobiden.com` and `http://mojobiden.com`. Other reports list the same two domains as BlackMatter C2 (Cyble, Cloudsek, BlackBerry). The ransomware is **BlackMatter**, the group that claims to be the successor of DarkSide and REvil.

---

## 9. Final answers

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

## 🔁 Re-running the checks

The WinDump commands from section 7 are saved in [`scripts/windump_hunt.cmd`](scripts/windump_hunt.cmd). The 3D graphics in `assets/` are generated by [`assets/make_assets.py`](assets/make_assets.py) with the Python standard library only.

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
