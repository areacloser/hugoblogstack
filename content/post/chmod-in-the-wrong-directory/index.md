---
title: "我只是想给几首歌改个权限"
slug: chmod-in-the-wrong-directory
description: "明明没给 chmod 加 -R，怎么连博客主题里的脚本都没法执行了？"
date: 2026-12-19
author: "Found Not George"
categories:
  - CS
tags:
  - linux
  - chmod
  - Git
  - 思考
draft: false
image: https://raw.gitcode.com/areacloser/hugoblogstack-image/raw/main/chmod-777.jpg
---

## 我什么时候动过这个文件？

今天给博客首页的文章卡片改了改样式。改完一看，除了那几行 CSS，Git 还给我列了这么两行东西。

```diff
-Subproject commit 3e123a30b79b5d52a3a8e88a9dd678fcfd28e418
+Subproject commit 3e123a30b79b5d52a3a8e88a9dd678fcfd28e418-dirty
```

各位不必费眼睛去找这两串字符有哪一位不一样了，前面 40 位全都一样，后面多了个 `-dirty`。

本站用的 Stack 主题是一个 Git 子模块。上面这两行的意思是，主题还在原来那个版本，里面却有本地改动。到底动了什么呢？

```console
$ git -C themes/hugo-theme-stack diff --summary
 mode change 100755 => 100644 demo/run.sh
```

好家伙，主题自带的示例站点里有个启动脚本，全文就一句 `hugo server --gc --themesDir=../..`。这句话一个字没变，脚本的执行权限却没了。

我连这个脚本是干什么的都得先打开看一眼，怎么会特意跑去把它的执行权限给去掉？

想了想，我大概知道是怎么回事了。这事还得从我想给 `~/Music` 里的几首歌改个权限说起。

## 幸好我没加 -R

当时我没看自己在哪个目录，敲了一句 `chmod 777 ./*` 就回车了。

至于一首歌为什么需要执行权限，还得允许其他人随便改它，这个问题问得好，我也想问问当时的自己。好像当时只是想让别的用户也能读这些歌，顺便给自己一个“我有权限改这个文件”的心理暗示。

更要命的是，我还在 `~/`，压根儿就没进 `Music`。

现在回过头来看，第一件该做的事大概是把手从键盘上拿开。按 [Zsh 的默认设置](https://zsh.sourceforge.io/Doc/Release/Expansion.html#Filename-Generation)，`./*` 匹配的是当前目录下一层名字不以点开头的条目。再加上我没给 [`chmod`](https://man7.org/linux/man-pages/man1/chmod.1.html) 加 `-R`，它改到 `Projects` 这个目录就打住了，离里面那个 `demo/run.sh` 还隔着好几层呢。

当然，光是把这一层的目录改得人人可写，就够我喝一壶了。当时我一慌，搬出了 `find`，从家目录一路往下找，普通文件统统改成 `644`，目录统统改成 `755`。

**好不容易没加的那个 `-R`，叫我用 `find` 给补上了。**

## 这两次到底差了多远

为了写这篇文章，我在临时目录里拿几个空文件比划了一下。下面的文件名和权限都是举例，两条命令都只打印结果。

先看看第一回 Shell 把哪些东西交给了 `chmod`。

```console
$ printf '%s\n' ./*
./Music
./Projects
```

再让 [`find`](https://man7.org/linux/man-pages/man1/find.1.html) 从同一个地方出发，只列普通文件，顺便把它们原来的权限也打出来。

```console
$ find . -type f -printf '%m %p\n' | LC_ALL=C sort
600 ./.ssh/example-key
644 ./Music/song.flac
700 ./.local/bin/clipboard
755 ./Projects/blog/demo/run.sh
```

这里面有哪一个文件是第一条命令改过的？

一个都没有。倒是我在“恢复权限”的时候，四个全照顾到了，连第一回躲过去的隐藏目录也没能幸免。

假如把左边那一列全改成 `644`，歌倒是原封不动。两个脚本都丢了执行权限，私钥却凭空多出了组内用户和其他用户的读权限。同一个 `644`，一头嫌少，一头嫌多。

## 用到哪儿，修到哪儿

SSH 和 GPG 都因为权限过松出了问题。拿 SSH 私钥来说，我自己明明还读得了它，可一旦别人也有权限读，[OpenSSH 就会忽略这个私钥文件](https://man.openbsd.org/ssh.1#FILES)。[GnuPG 也会检查自己的主目录和文件权限](https://www.gnupg.org/documentation/manuals/gnupg/GPG-Configuration-Options.html)，发现不安全的设置会给出警告。

另一头，平时自己用的剪贴板脚本没法直接执行了。Neovim 更新出了问题，Zed 的插件用不了，LM Studio 的运行时也起不来了。

这几件事写在一起，前后不过两三行字。可我平时哪会一边更新 Neovim，一边用 Zed 的插件，还顺手开个 LM Studio 呢？今天要用这个，发现这个坏了，等哪天想用另一个，再去修另一个。至于博客主题附带的示例站点，我平时连开都不会开，能指望我什么时候发现它的启动脚本坏了？

这回多亏 Git 管了个闲事。我又查了一下这个版本的 Stack（v4.0.3），看看整个仓库里有多少个标成可执行的普通文件。

```console
$ git -C themes/hugo-theme-stack ls-tree -r HEAD | grep '^100755 '
100755 blob 98f6d99cdc6a18320d6b0e22487abce30d4fc7a5	demo/run.sh
```

就这一个。难怪看起来跟我特意挑了它下手似的。

## “恢复”成多少？

这次修起来倒很简单。核对过文件内容和 Git 里的记录后，给这个脚本加回执行权限就好了。

```bash
chmod a+x -- themes/hugo-theme-stack/demo/run.sh
```

可上面那四个文件，要是我事先没把左边那一列打印出来，改完以后只给我看四个 `644`，我怎么知道哪个原来是 `700`，哪个是 `755`？

即便有 Git 帮忙，它对普通文件也只[区分可执行和不可执行两种模式](https://git-scm.com/docs/gitformat-index)。`700` 和 `755` 在它眼里都是 `100755`，它哪里记得我原来允不允许别人执行那个剪贴板脚本？

更让我后怕的是，脚本少了执行权限，我用它的时候迟早能发现。私钥多了读权限，事后我可以把权限改回来，可光看改回去的那几个数字，哪知道这期间有没有人读过它？

敲错第一条命令的时候，绝大部分文件原本的权限还好端端地留在那儿。我急着把它们“恢复”成一个看着眼熟的数字，亲手把这份现成的记录抹了。

所以，光给自己记一句“以后敲命令前看一眼 `pwd`”，我觉得还不够。万一哪天又敲错了，**在敲第二条命令之前，先弄清楚第一条到底改了哪些东西。** 能从备份、快照里查到原来权限的就照着还原，没动过的先别碰。

至于那几首歌，下次我打算先敲这两行。

```bash
pwd
find "$HOME/Music" -maxdepth 1 -type f -printf '%m %p\n'
```

其实，哪怕当时只敲了前面那句 `printf '%s\n' ./*`，我大概也能看出不对劲来。

毕竟我要改的是几首歌的权限。要是列出来的东西里面有个 `Music`，那我人还在门外呢。
