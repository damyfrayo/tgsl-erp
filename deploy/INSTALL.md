# Installing Group ERP on your own server

This guide is written for someone who is new to Linux. Type or paste each command exactly, one block at a time, and compare the result with **"You should see"**. If something looks different, stop and send the full message to Claude or your developer.

Do everything on the **test** server first. Repeat it on the **live** server only once the test site works.

What you end up with:

- ERPNext **version 16** + Frappe HR + this repository's `group_erp` app, running in Docker
- The site at `http://SERVER-IP:8080` inside the office, and at `https://erp.yourcompany.com` from outside through a Cloudflare Tunnel (no ports opened on your router)
- A daily backup, copied off-site

> Words in CAPITALS (like `SERVER-IP`, `erp.yourcompany.com`, `STRONG-PASSWORD`) are placeholders. Replace them with your own values. Store every password in your password manager.

---

## 0. Before you start

- [ ] A server or virtual machine with **Ubuntu Server 24.04 LTS** installed. Test server: 2 CPU cores, 8 GB RAM, 150 GB disk. Live server: 4 CPU cores, 16 GB RAM, 300 GB disk.
- [ ] You can log in to it with a user that can use `sudo`
- [ ] The server has internet access
- [ ] The GitHub repository for this app exists (see the main README), and you have a GitHub **access token** if the repository is private

Log in to the server (from your PC, in Windows Terminal or PowerShell):

```bash
ssh YOUR-USER@SERVER-IP
```

---

## 1. Update the server

```bash
sudo apt update && sudo apt upgrade -y
sudo timedatectl set-timezone Africa/Lagos
sudo reboot
```

Wait one minute, then log in again with `ssh`.

**You should see:** the login prompt again after the reboot.

---

## 2. Install Docker

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

Log out (`exit`) and log in again so the last line takes effect. Then check:

```bash
docker version
docker compose version
docker buildx version
```

**You should see:** version numbers for all three, with Docker Engine 23 or newer. No "permission denied".

---

## 3. Get the files

```bash
sudo mkdir -p /opt/erp && sudo chown $USER:$USER /opt/erp
cd /opt/erp
git clone https://github.com/frappe/frappe_docker
git clone https://github.com/damyfrayo/tgsl-erp group-erp
```

If the `group-erp` repository is private, Git asks for a username and password: use your GitHub username and your access token as the password.

**You should see:** two folders when you type `ls`: `frappe_docker` and `group-erp`.

---

## 4. Build the ERP image

This bundles ERPNext, Frappe HR and the Group ERP app into one image.

```bash
cd /opt/erp/frappe_docker
cp ../group-erp/deploy/apps.json apps.json
nano apps.json
```

In the editor, check the last address is `https://github.com/damyfrayo/tgsl-erp`. If the repository is private, put your token in the address like this: `https://YOUR-TOKEN@github.com/damyfrayo/tgsl-erp`. Save with **Ctrl+O, Enter**, exit with **Ctrl+X**.

Now build (this takes 15–40 minutes):

```bash
docker build \
  --build-arg=FRAPPE_PATH=https://github.com/frappe/frappe \
  --build-arg=FRAPPE_BRANCH=version-16 \
  --secret=id=apps_json,src=apps.json \
  --tag=group-erp:v1 \
  --file=images/layered/Containerfile .
```

**You should see:** at the end, a line like `naming to docker.io/library/group-erp:v1 done`. If it stops with red text, send the last 40 lines.

Delete the copy with your token once the build works:

```bash
rm apps.json
```

---

## 5. Settings file

```bash
cd /opt/erp/frappe_docker
cp example.env custom.env
nano custom.env
```

Make sure these lines exist with your values (add any that are missing):

```
CUSTOM_IMAGE=group-erp
CUSTOM_TAG=v1
PULL_POLICY=never
DB_PASSWORD=STRONG-DB-PASSWORD
FRAPPE_SITE_NAME_HEADER=erp.yourcompany.com
```

Save and exit. Then combine the settings into one file:

```bash
docker compose --env-file custom.env \
  -f compose.yaml \
  -f overrides/compose.mariadb.yaml \
  -f overrides/compose.redis.yaml \
  -f overrides/compose.noproxy.yaml \
  config > compose.custom.yaml
```

**You should see:** no output (that's good). `ls` now shows `compose.custom.yaml`.

---

## 6. Start the containers

```bash
docker compose -p erp -f compose.custom.yaml up -d
docker compose -p erp -f compose.custom.yaml ps
```

**You should see:** containers named `backend`, `frontend`, `db`, `redis-cache`, `redis-queue`, `queue-short`, `queue-long`, `scheduler` and `websocket` with status `running` (or `healthy`). `configurator` shows `exited (0)`, which is normal.

---

## 7. Create the site

Wait two minutes after step 6 so the database is ready. Then:

```bash
docker compose -p erp -f compose.custom.yaml exec backend \
  bench new-site erp.yourcompany.com \
  --mariadb-user-host-login-scope='%' \
  --db-root-password STRONG-DB-PASSWORD \
  --admin-password STRONG-ADMIN-PASSWORD \
  --install-app erpnext \
  --install-app hrms \
  --install-app group_erp

docker compose -p erp -f compose.custom.yaml exec backend \
  bench --site erp.yourcompany.com enable-scheduler
```

**You should see:** "Installing erpnext…", "Installing hrms…", "Installing group_erp…", then the command prompt again with no red errors.

Open `http://SERVER-IP:8080` in a browser on the office network and log in as **Administrator** with STRONG-ADMIN-PASSWORD. The setup wizard opens: choose **Nigeria**, currency **NGN**, and enter the **first** company (e.g. TekSphere Global Services Limited). The other companies are added afterwards, together with Claude.

---

## 8. Access from outside the office (Cloudflare Tunnel)

You need a domain on Cloudflare (free plan is fine).

```bash
curl -L --output cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i cloudflared.deb
cloudflared tunnel login
```

A link appears: open it on your PC, log in to Cloudflare and pick your domain. Then:

```bash
cloudflared tunnel create group-erp
cloudflared tunnel route dns group-erp erp.yourcompany.com
nano ~/.cloudflared/config.yml
```

Paste this (replace TUNNEL-ID with the id shown by `tunnel create`, and YOUR-USER):

```yaml
tunnel: TUNNEL-ID
credentials-file: /home/YOUR-USER/.cloudflared/TUNNEL-ID.json
ingress:
  - hostname: erp.yourcompany.com
    service: http://localhost:8080
  - service: http_status:404
```

Install it as a service so it starts on boot:

```bash
sudo cloudflared --config ~/.cloudflared/config.yml service install
sudo systemctl status cloudflared
```

**You should see:** `active (running)`. Open `https://erp.yourcompany.com` from your phone on mobile data: the login page appears with a padlock.

---

## 9. Daily backups

```bash
sudo mkdir -p /srv/erp-backups
chmod +x /opt/erp/group-erp/deploy/backup.sh
sudo SITE=erp.yourcompany.com /opt/erp/group-erp/deploy/backup.sh
```

**You should see:** `backup done: /srv/erp-backups/2026…`. Then schedule it every night at 01:30:

```bash
sudo crontab -e
```

Add this line at the bottom, save and exit:

```
30 1 * * * SITE=erp.yourcompany.com /opt/erp/group-erp/deploy/backup.sh >> /var/log/erp-backup.log 2>&1
```

**Off-site copy:** install rclone (`sudo apt install rclone`), run `rclone config` to connect cloud storage (Google Drive, Backblaze B2, S3 and others are supported), then add `RCLONE_REMOTE=yourremote:erp-backups` before `SITE=` in the crontab line. Ask Claude to walk you through `rclone config` the first time.

**Test a restore on the test server at least once a month.**

---

## 10. Updating Group ERP later

When the app changes on GitHub:

```bash
cd /opt/erp/frappe_docker
# re-create apps.json as in step 4, then build with a new tag:
docker build --no-cache \
  --build-arg=FRAPPE_PATH=https://github.com/frappe/frappe \
  --build-arg=FRAPPE_BRANCH=version-16 \
  --secret=id=apps_json,src=apps.json \
  --tag=group-erp:v2 \
  --file=images/layered/Containerfile .
rm apps.json
nano custom.env          # change CUSTOM_TAG=v2
docker compose --env-file custom.env -f compose.yaml -f overrides/compose.mariadb.yaml \
  -f overrides/compose.redis.yaml -f overrides/compose.noproxy.yaml config > compose.custom.yaml
sudo SITE=erp.yourcompany.com /opt/erp/group-erp/deploy/backup.sh     # always back up first
docker compose -p erp -f compose.custom.yaml up -d
docker compose -p erp -f compose.custom.yaml exec backend bench --site erp.yourcompany.com migrate
```

Always do this on the test server first.

---

## Useful commands

| What | Command |
| --- | --- |
| See container status | `docker compose -p erp -f /opt/erp/frappe_docker/compose.custom.yaml ps` |
| Restart everything | `docker compose -p erp -f /opt/erp/frappe_docker/compose.custom.yaml restart` |
| See recent errors | `docker compose -p erp -f /opt/erp/frappe_docker/compose.custom.yaml logs --tail 100 backend` |
| Disk space | `df -h` |
