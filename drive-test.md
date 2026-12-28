# Testing a drive

When geethdb says that something is saved, it is on the drive, and a power cut cannot take it away. That only holds if
the drive keeps its word, too. Some drives say that something is saved while it is only in their memory. This test
finds out.

It writes changes as fast as it can, remembers each one that was confirmed, and compares after the power was gone.
All of them have to be there, and none may be there in part.

## A drive that can be pulled out

Take one that has nothing else on it that matters, such as a USB stick:

```
geethdb drive-test F:\
```

While it writes, pull the drive out. Then connect it again. geethdb goes on by itself and says `PASSED` or
`THE TEST FAILED`.

## A whole computer

This takes a second computer that remembers what was confirmed. On that one:

```
geethdb drive-test watch --listen 0.0.0.0
```

On the computer to be tested, save your work in all programs. Then:

```
geethdb drive-test D:\ --watcher OTHER-COMPUTER:8440
```

Take its power away while it writes: pull the plug, or hold its button until it is off. A laptop goes on with its
battery, so use the button. Start it again and give the same command once more. It checks what is there, and says
`PASSED` or `THE TEST FAILED`.

Do this in a network that you trust. What goes over it is not encrypted, but it is nothing more than how many changes
were made.

## What was tested already

The same test ran in virtual computers with a real Linux, on the file systems ext4 and xfs. Their drives kept what was
written in a memory of their own until they were told to save it, as real ones do. The power failed 240 times in the
middle of writing. Any part of what was not saved was lost, in any order. All 186,000 changes that geethdb had confirmed
were still there. A drive that only says that it has saved something was found out every time.

That shows that geethdb tells the drive in time. It does not show whether your drive does what it is told, and it says
nothing about Windows and Mac. For that, there is this test.

## What the result means

- **`PASSED`** means that this cut has done no harm. The next one hits another moment, so do it five or ten times.
- **`THE TEST FAILED`** means that something is missing or damaged that was confirmed. Do not use this drive for a
  database, and keep the folder `geethdb-drive-test` on it if you want somebody to look at it.

The test makes a database of its own in the folder `geethdb-drive-test`, and removes it when the test was passed. It
never touches yours.

A power cut can also harm other files on the drive, and in rare cases the drive itself. So do not do this with a
computer that you cannot do without.
