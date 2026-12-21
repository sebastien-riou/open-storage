# S6 target guide: Raspberry Pi 3

## 1. Select and flash the SD card image

> Warning: flashing erases the selected drive. Back up your files and verify the drive name and capacity before continuing.

1. Download and install Raspberry Pi Imager from https://www.raspberrypi.com/software/.
2. Insert the SD card into the MacBook or a USB card reader.
3. Open Raspberry Pi Imager.
4. Select the Raspberry Pi 3 device option shown by Imager.
5. Select Raspberry Pi OS Lite (64-bit). Do not select a 32-bit image.
6. Under Storage, select the SD card. Check its capacity carefully.
7. Open OS customization and configure:
   - hostname: open-storage-s6
   - username and password or SSH key
   - SSH enabled
   - Wi-Fi credentials only if Ethernet will not be used
8. Click Write and wait for the operation to finish.
9. Safely eject the SD card.

## 2. Boot and verify the target

1. Insert the SD card into the Raspberry Pi 3 Model B or B+.
2. Connect Ethernet and power on the device.
3. Find its IP address in the router or Freebox client list.
4. Connect from the MacBook:

~~~bash
ssh <username>@<raspberry-pi-ip>
~~~

5. Run the following inside the Raspberry Pi:

~~~bash
uname -a
uname -m
cat /etc/os-release
free -h
lsblk -o NAME,MODEL,SIZE,ROTA,TRAN
~~~

The expected machine architecture is **aarch64**. Save the raw output with the test results.

## 3. Update and record the baseline

Install updates so the target uses a consistent baseline:

~~~bash
sudo apt update
sudo apt full-upgrade -y
~~~

Record the OS version, kernel, available memory, storage devices, and agent artifact version before starting the measurements.

## 4. Prepare the agent storage

Choose the storage that matches the intended deployment, such as the SD card or a USB disk. Record the mount point, filesystem, and device model.

For a local test directory:

~~~bash
sudo mkdir -p /srv/open-storage-s6
sudo chown "$USER":"$USER" /srv/open-storage-s6
~~~

If using a USB disk, identify and mount the correct partition first. Verify the device name with lsblk before mounting or formatting anything.

## 5. Install the representative agent

Use the actual distribution artifact intended for the home node. The native Linux package or binary is the minimum installation path; Docker support must be validated separately.

Do not substitute the Python prototype for product-agent validation.

Install the package or copy the binary to the target, then record its version and checksum:

~~~bash
sha256sum <agent-artifact>
~~~

Configure the agent with the same command, service, and storage layout intended for production.

## 6. Apply the S6 resource limits

The provisional S6 budget is 512 MiB of RAM for the agent and runtime, with correctness that does not depend on swap.

Apply the limit with the deployment mechanism being tested, such as a systemd service cgroup or a container memory limit. Record the exact mechanism and verify that it is active.

For a no-swap correctness run on a dedicated test Pi only, check active swap and then disable it:

~~~bash
swapon --show
sudo swapoff -a
~~~

Do not disable swap on a system with unsaved work. If swap cannot be disabled safely, record that limitation instead of claiming the no-swap criterion passed.

## 7. Run the S6 measurements

Measure the representative agent using its real CLI, API, service, and storage path.

- Startup: time from launch to the agent ready signal must be 30 seconds or less.
- Memory: peak agent and runtime RSS must be 512 MiB or less during startup, idle, and chunk I/O. Use the service or container cgroup memory peak when available.
- Idle CPU: average usage over 60 seconds must be 5% of one CPU or less.
- Chunk I/O: run 16 cycles of 4 MiB write, fsync, read, and SHA-256 verification through the agent storage path. Each cycle must complete within 30 seconds and the hashes must match.
- Stability: complete 60 seconds idle plus 16 chunk I/O cycles without errors, OOM kills, or unbounded memory growth.
- Thermal behavior: record temperature and throttling status on the Raspberry Pi.

A standalone dd test can be used as a raw disk sanity check, but it must be labeled separately and must not replace the agent storage-path measurement.

Useful checks include:

~~~bash
systemctl status <agent-service>
journalctl -u <agent-service> --since "10 minutes ago"
dmesg | tail -n 50
vcgencmd measure_temp
vcgencmd get_throttled
~~~

## 8. Record the results

Save the raw logs and a CSV with these fields:

~~~text
device,model,os_kernel,arch,deployment,agent_version,startup_s,peak_rss_mib,idle_cpu_pct_60s,io_cycle_seconds,errors,swap_used,temperature_c,throttled,notes
~~~

Repeat the guide on each target device. Do not mark the Raspberry Pi 3 Model B or Model B+ matrix rows complete until the representative agent has been measured on that hardware.
