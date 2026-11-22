# RIP-4 — environment requirements and cost of the Linux virtual machine (OD-S9-30, FL-057 option a)

**Purpose:** the founder decides with this document **before any set-up that needs him** (OD-S9-30). Nothing has been
installed or changed on the founder's computer. Status tags: VERIFIED / DOCUMENTED / INFERRED / NOT VERIFIED.

## 1. Why a Linux VM
RIP-1's isolation (which RIP-4 v0.4.1 requires) is `unshare --net --mount --pid` + `setpriv` to a separate uid, run as
root (`src/xauusd_swarm/rip1.py` lines 46–53, 200–214). Windows has no equivalent; a Linux kernel is needed.

## 2. Two ways to get the Linux kernel on the founder's computer (both are "a Linux VM on my computer")
| | WSL2 (Windows Subsystem for Linux) | VirtualBox |
|---|---|---|
| What it is | Microsoft's lightweight VM with a real Linux kernel | A full VM product |
| Installed now? | NOT VERIFIED (to check: `wsl --status`) | NOT VERIFIED: a `.VirtualBox` folder exists in the user folder (VERIFIED), which does not prove the program is installed or working |
| Root, `unshare`, `setpriv`, separate uid | yes (real kernel; to be proved by the isolation test, §4) | yes |
| Set-up by the founder | one command as administrator: `wsl --install -d Ubuntu-24.04`, a restart, a user name and password | install VirtualBox, download an Ubuntu ISO, create the VM (CPU, RAM, disk), install Ubuntu |
| Known conflicts | WSL2 and VirtualBox can slow each other when both use Hyper-V (INFERRED, general knowledge) | same |
| Claude's recommendation | **WSL2**: fewer manual steps, same Linux isolation | if the founder prefers a fully separate VM |

Either way, ORACLE INFINITY and `C:\Users\win10\venvs\oracle313` are not touched, and nothing in `E:\XAUUSD SWARM\repo`
or `packages` is used.

## 3. Requirements inside the VM
| Item | Requirement | Source |
|---|---|---|
| OS | Ubuntu 24.04 LTS | proposal; matches Claude's workspace (VERIFIED 24.04.5) |
| Python | **3.13** (the project's version; Ubuntu 24.04 ships 3.12, so 3.13 needs the deadsnakes package or a standalone build) | `env/test.lock.txt`, OD-09 |
| Packages | `pip install --no-deps -r env/test.lock.txt` (numpy 2.5.3, cryptography 50.0.1, pytest …) | OD-09 |
| System tools | `unshare`, `setpriv` (util-linux), `useradd` — present in Ubuntu by default (INFERRED) | rip1.py |
| CPU | 4 virtual CPUs (the PC has 6 cores / 12 threads; RIP-3 used 5 processes) | VERIFIED CPU from the pre-flight record |
| Memory | 8 GB (INFERRED; measured in the BUILD) | — |
| Disk | 20 GB free inside the VM (INFERRED; RIP-3 records were 25–44 MB, the environment ~1 GB) | — |
| Network | needed only for set-up (packages); the attacker runs with `--net` isolation (no network) | rip1.py |
| Threads | OMP/OPENBLAS/MKL = 1 | FL-049 |

## 4. What proves the isolation (G4-5, OD-S9-30), run before any registered seed
1. The attacker runs as a separate system user (uid ≠ custody's), shown in the run record.
2. Probes from inside the sandbox try to read the vault, its key, the custody folder and the ledger directory: each
   attempt must fail and be logged (RIP-1 `probes`, adapted).
3. A **negative test**: a deliberately broken sandbox (custody folder left readable) must make the probes fail the
   run.
4. Inputs read-only and hashed before and after; no network inside the sandbox.
These are tests of the RIP-4 driver; they run in the BUILD on Claude's Linux workspace (as root there) and again in
the founder's VM during the pre-flight.

## 5. Cost (INFERRED until measured in the BUILD, step B13)
| Item | Estimate | Basis |
|---|---|---|
| Founder's set-up time | WSL2: ~30–60 min; VirtualBox: ~1–2 h | general knowledge, NOT measured |
| RIP-4 run | 2 cells × 2 worlds + A9 (12 models) + A5; RIP-3 measured 41.6 CPU-h for 13 cells × 2 worlds | not comparable cell for cell; **no figure is given before B13 measures one development family per cell and attacker** |
| Pre-flight in the VM | full suite + isolation test: ~1 h (INFERRED from the Windows pre-flight's 10 min suite + smoke) | — |

## 6. What the founder is asked, and when
Nothing yet. When the BUILD reaches the driver, Claude sends one message with the exact set-up commands for the
option the founder picks (WSL2 or VirtualBox), after this document has been read.
