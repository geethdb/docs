# Another user for the server

While the server runs, every program of the same user can look into its memory, also if the key has a
[password](encryption.md#a-password-for-the-key). If the server runs as another user, your own programs
cannot do that any more, and they cannot open its files either. They only get in with a token, like everybody else.

## On Windows

**This has not been tried from beginning to end on a real computer yet.** Its parts were tested one by one, without the
rights of an administrator. The database that you have now stays as it is, so you can go back at any time.

1. Stop the server: `geethdb stop`.
2. Look at what will be done. This changes nothing:

   ```
   geethdb service script
   ```

3. Open PowerShell with **Run as administrator**, go to the folder with your database, and run

   ```
   geethdb service install
   ```

   After `install`, all options of `geethdb serve` can follow, such as `--listen 0.0.0.0`.

This makes a **copy** of your database with a new key, and shows the key. Write it down. Then it lets Windows start the
server with the computer:

| | Where | Who can use it |
|---|---|---|
| The program | `C:\Program Files\geethdb` | administrators can change it |
| The database, its keys and what went wrong | `C:\ProgramData\geethdb` | only administrators and the server, as `LOCAL SERVICE` |

With `--listen`, the firewall also lets others in, from private networks and those of a company. For public
networks, you have to allow that yourself.

Your programs now need the token of a [user](users.md). In the window of the administrator:

```
geethdb --data C:\ProgramData\geethdb\data users add ada write
```

All commands that work on the database itself, such as `backups to`, need this window and `--data`, too.

- **Backups** go on in the same folder, and the server has to be able to write there now. `service install` shows the
  line that allows it. After a minute, `backups` shows whether it works.
- **A [witness](witness.md)** goes on as well, and tells the copy and the old database apart.

| Command | |
|---|---|
| `geethdb service` | whether it is on |
| `geethdb service install [OPTIONS]` | also for a new version of the program or for other options. Stop the server before. The database stays |
| `geethdb service remove` | start it no more. The database stays where it is |

When the service has everything you need, delete the old database, because your user can still read that one.

## On Linux

There, systemd does the same. **This example has not been tried yet.**

```
sudo useradd --system --home-dir /var/lib/geethdb --shell /usr/sbin/nologin geethdb
sudo install -d -o geethdb -g geethdb -m 700 /var/lib/geethdb
sudo install -m 755 target/release/geethdb /usr/local/bin/geethdb
sudo -u geethdb geethdb --keys /var/lib/geethdb/keys --data /var/lib/geethdb/data init
```

Write down the key that the last line shows. Put this in the file `/etc/systemd/system/geethdb.service`:

```ini
[Unit]
Description=The server of geethdb
After=network-online.target
Wants=network-online.target

[Service]
User=geethdb
ExecStart=/usr/local/bin/geethdb --keys /var/lib/geethdb/keys --data /var/lib/geethdb/data serve
Restart=on-failure
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/var/lib/geethdb

[Install]
WantedBy=multi-user.target
```

Then `sudo systemctl enable --now geethdb` starts it, now and with the computer.

## Limits

- **Administrators can still read everything.** So can a program that you start as an administrator.
- In these folders, the key lies next to the database, protected by the rights of the folder. Somebody who takes out the
  drive can read both, unless the whole drive is encrypted, for example with BitLocker or LUKS.
- `service install` does not work for members of [replica sets](replicas.md) yet.
- **On Windows, the server does not have this user for itself.** `LOCAL SERVICE` is also the user of a few services of
  Windows. They could read the database, too, but your own programs cannot.
