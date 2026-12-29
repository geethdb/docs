# Connecting over the internet

A server on the open internet is found by strangers within minutes. With `--devices-only`, geethdb does not talk to them
at all: only computers that you have invited can connect, and other servers of the same database.

## Start the server

```
geethdb serve --listen 0.0.0.0 --name db.example.com --devices-only
```

`--name` is the name or the address by which others reach this computer. In your router or firewall, let TCP port 8401
through to it. No other port is needed. If you cannot change the router, use [a relay](relay.md).

## Invite a computer

On the server:

```
geethdb devices add laptop
geethdb users add ada write --password
```

The first line shows a command to run on the laptop. The second one makes a [user](users.md) for the person who works
there. The laptop only opens the way; what somebody may do depends on the user.

On the laptop, run what the first line has shown:

```
geethdb connect "geethdb-device://..."
```

**This works once, within an hour.** Until then, keep the line secret, because whoever uses it first is the laptop. If
the command says that the invitation is not valid although nobody has used it on this laptop, somebody else may
have: remove the device on the server and invite it again.

From the second time on, this is enough:

```
geethdb connect
```

While it runs, the laptop has the address `127.0.0.1:8401`, which leads to the server through an encrypted connection:

| For | Use |
|---|---|
| a browser | `http://127.0.0.1:8401/`, which shows geeth navigator. Sign in with the name and the password of the user |
| your programs | `geethdb://TOKEN@127.0.0.1:8401` |
| commands | `geethdb --server geethdb://127.0.0.1:8401 --as ada query "SELECT ..."` |

If the laptop has a geethdb server of its own, that port is taken. `geethdb connect --port 8501` uses another one.

## Change it

On the server, or anywhere as an admin:

| Command | |
|---|---|
| `geethdb devices` | show the devices, and invitations that nobody has used yet |
| `geethdb devices add NAME` | invite one |
| `geethdb devices remove NAME` | shut one out. That counts at once, also for connections that are open |

On the computer that was invited:

| Command | |
|---|---|
| `geethdb connect HOST:8401` | connect to one of several servers |
| `geethdb connect --list` | show the servers that it can connect to |
| `geethdb connect --forget HOST:8401` | delete the key for one of them |

If a laptop is lost, remove it on the server, and give its user a new token: `geethdb users token ada`.

## Only from some addresses

If you know from where others connect, let nobody else even knock:

```
geethdb serve --listen 0.0.0.0 --allow 203.0.113.7,10.0.0.0/8
```

Everything from other addresses is dropped before a single byte is read. This works with and without `--devices-only`.
The other servers of a replica set or cluster must be in the list, too. Programs on the computer of the server
can always connect.

## With replicas and clusters

An invitation counts for all servers, and the line names all members of the replica set. If the one that a device talks
to fails, `geethdb connect` goes on with the next one. Start every server with `--devices-only`: each decides for
itself.

A new server can still join with an [invitation for servers](replicas.md#start-one). While such an invitation is open,
unknown servers get as far as showing it, and no further.

## How it works

- **The device has a key of its own,** which never leaves it. On Windows, only the user who ran the command can open it.
  The server knows nothing but the fingerprint of the certificate that belongs to the key.
- **Both sides prove who they are** while the TLS 1.3 connection is made. The device knows the fingerprint of the server
  from the invitation, so nobody can pretend to be the server.
- **Strangers only reach the encryption library.** Somebody without a known certificate is cut off right after the
  greeting. Apart from that library, which is [rustls](https://github.com/rustls/rustls), nothing in the server looks
  at what they send. Passwords, tokens and queries come much later.
- **The journal** shows the name of the device next to the address: see
  [Who has done what](users.md#who-has-done-what).

## Limits

- No [expert from outside](security.md) has checked geethdb yet. `--devices-only` leaves strangers very little to
  attack, but it does not replace such a check.
- Somebody with many computers can keep a server busy, so that new connections have to wait. `--allow` helps, and so
  does a firewall in front of it.
- Every program on the invited computer can use the way to the server. It still needs a user.
- After a request to a server that is gone, `geethdb connect` can take some seconds to go on with another one.
- A server that was removed from a replica set while it was not running is not told so with `--devices-only`. It just
  cannot connect any more.
