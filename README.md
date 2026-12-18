# manpages-darwin-zh

macOS 手册页的简体中文翻译，主要是系统调用和 C 库函数。

原文取自 [Apple OSS Distributions](https://github.com/apple-oss-distributions)，对应
macOS 26.5。页面大多源自 BSD，但描述的是 Darwin 的行为，不一定适用于
FreeBSD 等系统，更不适用于 Linux。Linux 用户请使用
[manpages-zh](https://github.com/man-pages-zh/manpages-zh)。

> 译文由 AI 翻译 (Gemini 4 Hydrogen
> High)，经脚本检查格式，并做过部分人工校对，可能有误。<br>
> 涉及返回值、错误条件等细节时，请以英文原文为准。

## 安装

无需 `sudo`，不会改动系统文件。

1. clone 本仓库：

   ```sh
   git clone https://github.com/lachsargument/manpages-darwin-zh.git ~/.local/share/manpages-darwin-zh
   ```

2. 将下面两行添加到 `~/.zshrc`：

   ```sh
   manzh=~/.local/share/manpages-darwin-zh
   export MANPATH="$manzh::$manzh/"
   ```

3. 打开新的终端窗口，试一下：

   ```sh
   man 3 getline
   ```

没有翻译的页面仍显示系统自带的英文版。

路径要写两次，因为 macOS 的 `man` 在指定章节时（例如 `man 3 getline`）取最后一个匹配，不指定时（例如 `man getline`）取第一个。第二次末尾的 `/` 不可省略，否则会被当作重复路径忽略。

查看原文可以使用：

```sh
MANPATH= man 3 getline
```

或者，你也可以不更改 `MANPATH`，而是改用别名 `zhman`。保留 `man` 以便查看原文。

1. 编辑 `~/.zshrc`：

   ```sh
   manzh=~/.local/share/manpages-darwin-zh
   alias zhman='MANPATH="$manzh::$manzh/" man'
   ```

2. 打开新的终端窗口，试一下：

   ```sh
   zhman 3 getline
   ```

### 使用半角标点（可选）

译文默认用全角标点。`man` 会在每个分句后加一个空格。全角标点后面的空格看起来可能多余。如果更喜欢半角逗号和句点，可以生成半角版：

```sh
cd ~/.local/share/manpages-darwin-zh
uv run tools/manzh.py half
```

然后编辑 `~/.zshrc`：

```sh
manzh=~/.local/share/manpages-darwin-zh/half
```

更新译文后需要重新生成一次。

### 更新

```sh
git -C ~/.local/share/manpages-darwin-zh pull
```

### 卸载

删除 `~/.zshrc` 里的那两行，然后删除 `~/.local/share/manpages-darwin-zh` 目录。

### 中文显示乱码问题

`man` 需要 UTF-8 区域设置。运行 `locale`，如果 `LC_CTYPE` 不是以 `UTF-8` 结尾，在 `~/.zshrc` 里添加：

```sh
export LANG=en_US.UTF-8
```

## 已翻译的页面

| 章节 | 页面 |
| --- | --- |
| 1 命令 | `ed` |
| 2 文件 | `open` `close` `read` `write` `lseek` `stat` `rename` |
| 2 进程 | `fork` `execve` `wait` `pipe` `dup` `sigaction` |
| 2 其他 | `intro` `ioctl` |
| 3 内存与字符串 | `malloc` `memcpy` `memmove` `string` `strerror` `strtol` `ctype` |
| 3 输入输出 | `stdio` `fopen` `fclose` `fread` `getline` `ferror` `fflush` `printf` `mktemp` `popen` |
| 3 终端 | `tcsetattr` `ttyname` |
| 3 其他 | `assert` `getopt` `regex` `setjmp` `setlocale` `system` |
| 4 设备 | `termios` |
| 7 其他 | `re_format` |

同一页里的函数也可查，例如 `fwrite`、`realloc`、`snprintf`、`mkstemp`、`waitpid`、`isatty`。

## 翻译约定

- 小节标题（`NAME`、`SYNOPSIS` 等）保留英文。`mandoc` 靠它们排版。
- 函数原型、代码示例和 errno 消息保留英文，方便对照程序的实际输出。
- 源文件里每个分句单独占一行。`mandoc` 只在空格处换行。
- 译文一律用全角标点，作为唯一的源文件。半角版由脚本生成。

## 参与翻译

如果发现有错译，可以直接修改 `man*/` 下的文件，然后运行检查：

```sh
uv run tools/manzh.py check
```

新增一页需要 [uv](https://docs.astral.sh/uv/)、Xcode 或 Command Line Tools，以及已登录的 Antigravity CLI。

以 `open(2)` 为例：

1. 在 `pages.txt` 里加一行，写明页面、来源仓库、版本标签和文件路径：

   ```
   man2/open.2  xnu  xnu-12377.121.6  bsd/man/man2/open.2
   ```

2. 依次运行：

   ```sh
   uv run tools/manzh.py fetch man2/open.2      # 下载原文到 en/
   uv run tools/manzh.py translate man2/open.2  # 翻译并检查
   uv run tools/manzh.py link man2/open.2       # 为同页的其他函数建立链接
   ```

`check` 会核对许可证声明、函数原型、代码示例和宏是否与原文一致，以及有没有超宽的行。没通过检查的译文放在 `rejected/`。脚本查不出意思是否译对，请对照原文通读一遍。

## 许可证

每一页沿用原文的许可证，声明保留在文件开头。多数为 BSD。

- `malloc(3)` 使用 [APSL 1.1](LICENSES/APSL-1.1.txt)。
- `open(2)` 同时使用 BSD 和 [APSL 2.0](LICENSES/APSL-2.0.txt)。
- `ed(1)` 的页面没有声明，按其源码使用 [BSD 2-Clause](LICENSES/BSD-2-Clause-ed.txt)。

`tools/` 下的脚本使用 [BSD 2-Clause](LICENSES/BSD-2-Clause.txt)。

本项目与 Apple 无关。
