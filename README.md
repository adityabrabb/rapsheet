# Rapsheet

**Finds what your public repository tells people about you.**

A rap sheet is the list of everything the police have on somebody. This is the
one your repository keeps on you.

Secret scanners look for keys. Rapsheet looks for *you*: the friend named in an
old README, a sentence from your diary, your private e-mail address on every
commit, the photo that knows where you live. You show it a folder that stays
private, such as your notes, and it checks that nothing from there is public,
in every version of every file.

```console
$ rapsheet kites --private ~/notes

kites: 7 telling things in 6 files, old versions included

  e-mail address on the commits: mira@miras-own-kites.in
      2 of 2 commits

  name: Dev Solanki
      commit messages

  name: Rohan Mehta
      README.md (only in an old version)

  name: Ronu
      draft.md (not committed yet)

  phone number: +44 20 7946 0123
      draft.md (not committed yet)

  photo that says where it was taken: kite.jpg

  same words as in your notes: "soak the spars overnight and rub them with linseed oil twice"
      tips.md
      in your notes: Diary/Spring.md

  Maybe nothing, only words you also use: Tools
```

Everything happens on your computer. It only goes online when you give it the
address of a repository, and then only to download that.

## Install

You need Python 3.10 or newer, and git.

```sh
pip install git+https://github.com/adityabrabb/rapsheet
```

## Use it

```sh
rapsheet                                    # the repository you are in
rapsheet ~/code/kites --private ~/notes     # what is about to be public
rapsheet you/kites --private ~/notes        # what is public already, as a stranger
rapsheet --name "Rohan Mehta" --allow Obsidian
```

`--private` can be an Obsidian vault, any folder of text files, or one with
your contacts in it (`.vcf`). Use it as often as you like. Long options fit in
a file, one per line: `rapsheet @my-options.txt`.

Check all your public repositories with the GitHub command line:

```sh
rapsheet $(gh repo list --visibility public --json nameWithOwner --jq '.[].nameWithOwner') --private ~/notes
```

Check before every push, by putting this in `.git/hooks/pre-push`:

```sh
#!/bin/sh
exec rapsheet --private ~/notes
```

It ends with 1 when it found something, 0 when it did not, and 2 when it could
not look.

## What it looks for

- **Names** of your notes, their aliases, the links between them and your
  contacts, however they are spelled: *Rohan Mehta*, `rohan_mehta`,
  `RohanMehta`. A title that you also use as an ordinary word, such as
  *Tools*, is only listed as a maybe.
- **Sentences**: six words in the same order as in your notes. What stands in
  three or more notes counts as a template and is ignored.
- **Addresses** of any kind: e-mail, phone, folders with your user name, the
  address of your computer, and the e-mail address on each commit.
- **Photos** (JPEG) that carry the place where they were taken.
- **Keys** of a few big services. For those,
  [gitleaks](https://github.com/gitleaks/gitleaks) knows many more.

It cannot read what is *in* a picture, a PDF or a video, and it does not know a
name that is not in your notes. Look at those yourself.

## It found something. Now what?

Deleting the line is not enough, because the old version stays. Make the
repository private first. Then either rewrite its history with
[git-filter-repo](https://github.com/newren/git-filter-repo), or start a new
repository from the files as they are now. GitHub can keep showing old commits
of a repository to anyone who has the link, so a new one is safer.

For the address on your commits, switch on *Keep my email addresses private*
in GitHub's e-mail settings and use the address it shows you:

```sh
git config --global user.email "12345678+you@users.noreply.github.com"
```

Made while publishing [Neurodrill](https://github.com/adityabrabb/neurodrill), a tool
that reads somebody's whole life and must not publish it.

MIT licence.
