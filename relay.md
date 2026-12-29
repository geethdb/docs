# A relay

Many servers cannot be reached from outside: the router belongs to somebody else, or the provider does not give the
computer an address of its own. A relay solves this. It is a small geethdb program on a computer that everybody can
reach, such as a rented one. Your server calls the relay, and the relay leads others to your server.

**The relay cannot read your data.** The encrypted connection begins on the computer that connects and ends at your
server. The relay only passes it on.

If you can open a port in your router, you don't need a relay. [Connecting over the internet](devices.md) tells how.

## Set it up

**1. On the computer that everybody can reach,** install geethdb and let your server use the relay. After `--at` comes
the name or the address of this computer:

```
geethdb relay add office --at relay.example.com
geethdb relay
```

The first line shows a command for your server. The second one starts the relay, which works until you press Ctrl+C.
Let TCP ports 8402 and 8411 through in the firewall: servers use the first one, and those who want to reach `office`
the second one.

**2. On the computer of the database,** run what the first line has shown, and start the server:

```
geethdb relay use "geethdb-relay://..."
geethdb serve
```

Nothing has to be opened in the router. If the server runs already, stop it and start it again.

**3. Invite a computer,** also on the computer of the database:

```
geethdb devices add laptop
geethdb users add ada write --password
```

The invitation leads through the relay by itself. On the laptop, everything is as in
[Connecting over the internet](devices.md#invite-a-computer).

## Without an invitation

Only computers that you have invited get through the relay. If others should be able to connect with nothing but a user,
for example programs in the cloud, say so:

```
geethdb relay use "geethdb-relay://..." --anyone
```

`geethdb users add` then shows a line that leads through the relay. This gives strangers more to attack, so invite the
computers if you can.

## Change it

On the computer of the relay:

| Command | |
|---|---|
| `geethdb relay list` | show the servers that may use it, and where each one is reached |
| `geethdb relay add NAME` | let one more server use it. It gets the next free port, or the one after `--caller-port` |
| `geethdb relay remove NAME` | shut one out. Whoever is connected to it is cut off |
| `geethdb relay --port 443` | listen for servers at another port than the one in `--at` |
| `geethdb relay --listen ADDRESS` | listen only at one address of this computer |

A relay that runs notices changes within a second. On the computer of the database, `geethdb relay leave` ends it.

## How it works

- **The line.** The server keeps one encrypted connection to the relay open. Both sides know each other: the server
  knows the fingerprint of the relay from the line that you copied, and the relay knows the one of the server. If the
  line breaks, the server calls again by itself.
- **A caller.** Each server has a port of its own on the relay. If somebody connects there, the relay tells the server,
  and the server calls the relay once more for this caller.
- **Who may come in** is decided by your server, never by the relay. Whoever comes through a relay counts as somebody
  from outside. They need the encryption, and never have the rights of a program on the same computer.
- **Secrets.** The relay keeps its own secret and the fingerprints of the servers, but not their secrets. The database
  keeps the line to the relay in its folder, encrypted like everything else.

## Limits

- The relay sees who connects when, and how much they send. Whoever controls it can also cut everybody off.
- The address of a caller comes from the relay. A [limit to addresses](users.md#from-where-and-for-how-long) and the
  journal are only as honest as the relay is. An invited computer is always proven, because your server checks its
  certificate itself.
- Everything goes through the relay, so it can't be faster than the connection of that computer.
- One server has at most 512 callers at the same time.
- The members of a replica set and the groups of a cluster can't reach each other through a relay. If several members
  use one, an invitation only names the way to the member that made it.
- The relay was tested with real programs on one computer, not yet across the internet. No
  [expert from outside](security.md) has checked it.
