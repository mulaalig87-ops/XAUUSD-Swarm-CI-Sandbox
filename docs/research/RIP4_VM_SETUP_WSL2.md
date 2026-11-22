# RIP-4 — WSL2 set-up commands for the founder's computer (OD-S9-30, FL-057 option a)

Follows `RIP4_VM_REQUIREMENTS.md` (WSL2 recommended there). Nothing here has been run on the founder's computer.
Each step says who runs it, where, and what to send back. **No registered seed runs in any step below**: the isolation
proof uses the BUILD rehearsal (base 6453, reduced sizes, `mode: rehearsal`). ORACLE INFINITY and
`C:\Users\win10\venvs\oracle313` are not touched; `E:\XAUUSD SWARM\repo` and `packages` are not used.

## Step 0 — check what exists (read-only; normal PowerShell)
```powershell
wsl --status
wsl -l -v
```
Send the output. Skip step 1 only if the dedicated distribution `xauusd-rip4` is already listed; an existing `Ubuntu-24.04` is never used (FD-01).

## Step 1 — a dedicated distribution (normal PowerShell)
```powershell
wsl --install Ubuntu-24.04 --name xauusd-rip4
```
The existing `Ubuntu-24.04` is not used. `.wslconfig` (`swap=0`) is not changed.
After the restart, Ubuntu opens and asks for a user name and password (your choice; not sent to anyone).

## Step 2 — resources: NOT applied (FD-01: `.wslconfig` affects every distribution; defaults suffice with one thread)
For reference only:
Create `C:\Users\win10\.wslconfig` with:
```ini
[wsl2]
processors=4
memory=8GB
```
```powershell
wsl --shutdown
```

## Step 3 — Python 3.13 and tools (inside the dedicated distribution `xauusd-rip4`, FD-01: separate from the existing `Ubuntu-24.04`)
```bash
sudo apt update && sudo apt install -y software-properties-common git util-linux
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt update && sudo apt install -y python3.13 python3.13-venv
python3.13 --version; which unshare setpriv useradd
```

## Step 4 — the code (inside Ubuntu), from a bundle Claude places in `E:\XAUUSD SWARM\rip4_transfer\`
The bundle is placed only after the founder's line for the BUILD package; its sha256 is given with it.
```bash
sha256sum "/mnt/e/XAUUSD SWARM/rip4_transfer/rip4_build.bundle"
git clone -b rip4/build "/mnt/e/XAUUSD SWARM/rip4_transfer/rip4_build.bundle" ~/xauusd-swarm
cd ~/xauusd-swarm && git config core.hooksPath hooks && git log -1 --format='%H %T'
sudo python3.13 -m venv /opt/rip4env && sudo /opt/rip4env/bin/pip install --no-deps -r env/test.lock.txt && /opt/rip4env/bin/pip check
# FL-060: the venv must be outside /home (the sandbox user cannot reach /home)
```

## Step 4b — host hardening (FL-061; inside Ubuntu)
```bash
sudo find / \( -path /proc -o -path /sys -o -path /mnt \) -prune -o -type d -perm -0002 -print 2>/dev/null
sudo chmod o-w /run/shm /var/crash
printf '[boot]\nsystemd=true\ncommand="chmod o-w /run/shm /var/crash"\n\n[user]\ndefault=win10\n' | sudo tee /etc/wsl.conf
```
After it, only directories RIP-1 hides (`/tmp`, `/var/tmp`, `/run/lock`, `/dev/shm`) may remain world-writable; the probes
decide. Check again after `wsl --terminate xauusd-rip4`.

## Step 5 — isolation proof (inside Ubuntu, as root; G4-5, FL-057 condition)
```bash
cd ~/xauusd-swarm
sudo env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src \
  /opt/rip4env/bin/python -m pytest -q -p no:cacheprovider tests/test_rip4_rehearsal.py \
  tests/test_rip1.py -k "rehearsal or negative or isolation or adversarial" 2>&1 | tee ~/rip4_isolation.txt
```
Expected: every selected test passes (the rehearsal takes about 8 minutes on 2 cores). Send `~/rip4_isolation.txt`
(copy it to `E:\XAUUSD SWARM\` with `cp ~/rip4_isolation.txt "/mnt/e/XAUUSD SWARM/"`).

## Step 6 — full suite in the VM (pre-flight)
```bash
cd ~/xauusd-swarm && /opt/rip4env/bin/python -m pytest -q -p no:cacheprovider 2>&1 | tail -5
```
FL-057 closes only when steps 5 and 6 pass in the VM. The RUN itself needs a separate founder authorisation
(OD-S9-29) recorded in `docs/research/RIP4_RUN_AUTHORISATIONS.json` and `docs/DECISIONS.md`.
