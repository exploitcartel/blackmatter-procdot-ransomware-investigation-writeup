@echo off
REM WinDump commands used in section 7 of the write-up.
REM Run from the WinDump-for-Npcap-0.3 folder. Adjust PCAP if the evidence is somewhere else.
set PCAP=C:\Users\Administrator\Desktop\Analysis Files\traffic.pcap

echo === every User-Agent in the capture ===
x64\WinDump.exe -nn -A -r "%PCAP%" | findstr /i "User-Agent"

echo === POST requests, the redsonic header and Cisco Umbrella ===
x64\WinDump.exe -nn -A -r "%PCAP%" | findstr /i "POST redsonic umbrella" > "%USERPROFILE%\Desktop\out.txt"
more "%USERPROFILE%\Desktop\out.txt"
