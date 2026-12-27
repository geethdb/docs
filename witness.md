# A witness on another computer

Somebody who controls the computer of a database can put back an older copy of everything: the database and what geethdb
has written down [next to the key](encryption.md#an-older-copy-of-the-database). To this computer, all of it looks
right. A **witness** is a geethdb server on another computer that remembers how far the database was. It gets a few
numbers, and none of your data.

[Replicas](replicas.md) do the same and more, but each one needs the space for all data. A witness needs next to
nothing, and one server can be the witness of many databases.

## Set it up

The witness is any geethdb server that the computer of your database can reach. On the computer of the witness:

```
geethdb serve --listen 0.0.0.0
geethdb witness invite shop
```

`shop` is the name that your database gets there. The second line shows what to run on the computer of the database:

```
geethdb witness ask geethdb://...
```

The line has a token in it, so send it on a safe way. All that anybody can do with it is to say how far this
database is. The database has to be [encrypted](encryption.md).

## What happens then

- `geethdb serve` and the shell tell the witness once a second how far the database is, if something has changed.
- Before any command opens the database, it asks the witness. If the database is older than the witness knows, it does
  not open, and the command says why.
- **If the witness does not answer,** the command warns and goes on, so that your work does not depend on another
  computer. The server keeps asking. If it hears later that the database is older, it stops.
- If the database had gone on with an older copy while the witness did not answer, the witness remembers that for good.
  `geethdb witness` shows it on both computers until you clear it. An older copy that was refused has changed nothing,
  so that one is not in the list. Put the right one back, and all is well.

| Command | On which computer | |
|---|---|---|
| `geethdb witness` | both | how it is, and when it was last heard of |
| `geethdb witness invite NAME` | witness | take one more database |
| `geethdb witness ask geethdb://...` | database | use that witness |
| `geethdb witness off` | database | have none any more |
| `geethdb witness forget NAME` | witness | forget how far that database was |

If you put back an older copy on purpose, both have to agree. Run `geethdb trust` on the computer of the database, and
`geethdb witness forget NAME` on that of the witness.

## Limits

- The witness has to belong to somebody whom an attacker does not control as well. On the same computer, it is useless.
- A copy from before the witness was set up does not know that there is one. It opens without a question, but the list
  on the witness shows that nobody has heard of the database since. So look there now and then.
- Changes from the last second or two can be missing without being noticed.
- A server with [`--devices-only`](devices.md) cannot be a witness, because it does not let the database in.
- The witness notices, and does not restore anything. For that you need [backups](backups.md).
