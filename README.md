# manpages-darwin-zh

macOS（Darwin）手册页的简体中文翻译，主要是系统调用和 C 库函数。

原文取自 [Apple 开源仓库](https://github.com/apple-oss-distributions)，对应
macOS 26.5。这些页面大多源自 BSD，但描述的是 Darwin 的行为，不一定适用于
FreeBSD 等系统，更不适用于 Linux。Linux 用户请使用
[manpages-zh](https://github.com/man-pages-zh/manpages-zh)。

> 译文由 AI 翻译 (Gemini 4 Hydrogen
> High)，经脚本检查格式，并做过部分人工校对，可能有错。<br>
> 涉及返回值、错误条件等细节时，请以英文原文为准。

## 在 macOS 上安装

不需要 `sudo`，也不会改动系统文件。

1. 下载到本地：

   ```sh
   git clone https://github.com/lachsargument/manpages-darwin-zh.git ~/.local/share/manpages-darwin-zh
   ```

2. 把下面两行加到 `~/.zshrc`：

   ```sh
   manzh=~/.local/share/manpages-darwin-zh
   export MANPATH="$manzh::$manzh/"
   ```

3. 打开一个新的终端窗口，试一下：

   ```sh
   man 3 getline
   ```

没有翻译的页面仍然显示系统自带的英文版。

路径要写两次，是因为 macOS 的 `man` 在指定章节时（`man 3 getline`）取最后一个匹配，不指定时（`man getline`）取第一个。第二次末尾的 `/` 不能省略，否则会被当作重复路径忽略。

### 使用半角标点（可选）

译文默认用全角标点。`man` 会在每个分句后加一个空格，全角标点后面的空格看起来有点多余。
如果更喜欢半角逗号和句点，可以生成一份半角版（需要 [uv](https://docs.astral.sh/uv/)）：

```sh
cd ~/.local/share/manpages-darwin-zh
uv run tools/manzh.py half
```

然后把 `~/.zshrc` 里的第一行改成：

```sh
manzh=~/.local/share/manpages-darwin-zh/half
```

更新译文后需要重新生成一次。

### 查看英文原文

```sh
MANPATH= man 3 getline
```

系统调用和 C 库函数的英文页面随 Xcode 或命令行工具提供。如果找不到，先运行 `xcode-select --install`。

### 更新

```sh
git -C ~/.local/share/manpages-darwin-zh pull
```

### 卸载

删除 `~/.zshrc` 里的那两行，再删除 `~/.local/share/manpages-darwin-zh` 目录。

### 中文显示为 `<?>` 或乱码

`man` 需要 UTF-8 区域设置。运行 `locale`，如果 `LC_CTYPE` 不是以 `UTF-8` 结尾，
在 `~/.zshrc` 里加上：

```sh
export LANG=en_US.UTF-8
```

## 已翻译的页面

| 章节 | 页面 |
| --- | --- |
| 1 命令 | `ed` |
| 2 系统调用 | `intro`（errno 列表） `rename` `sigaction` |
| 3 内存与字符串 | `malloc` `memcpy` `memmove` `string` `strerror` `strtol` `ctype` |
| 3 输入输出 | `stdio` `fopen` `fclose` `fread` `getline` `ferror` `fflush` `printf` `mktemp` `popen` |
| 3 其他 | `assert` `getopt` `regex` `setjmp` `setlocale` `system` |
| 7 其他 | `re_format`（正则表达式语法） |

写在同一页里的函数也能直接查，例如 `fwrite`、`realloc`、`snprintf`、`mkstemp`。

## 翻译约定

- 小节标题（`NAME`、`SYNOPSIS` 等）保留英文。`mandoc` 靠它们排版，译成中文后函数原型会挤成一团。
- 函数原型、代码示例和 errno 消息保留英文，方便对照程序的实际输出。
- 源文件里每个分句单独占一行。`mandoc` 只在空格处换行，不这样做，长句会超出屏幕。
  代价是标点后面会多一个空格。
- 译文一律用全角标点，它是唯一的源文件。半角版由脚本生成，不提交，也不要手动修改。

## 参与翻译

发现译错，可以直接修改 `man*/` 下的文件，然后运行检查：

```sh
uv run tools/manzh.py check
```

新增一页需要 [uv](https://docs.astral.sh/uv/)、Xcode 或命令行工具，以及已登录的
Antigravity 命令行工具 `agy`。以 `open(2)` 为例：

1. 在 `pages.txt` 里加一行，写明页面、来源仓库、版本标签和文件路径：

   ```
   man2/open.2  xnu  xnu-12377.121.6  bsd/man/man2/open.2
   ```

2. 依次运行：

   ```sh
   uv run tools/manzh.py fetch man2/open.2      # 下载英文原文到 en/
   uv run tools/manzh.py translate man2/open.2  # 翻译并检查
   uv run tools/manzh.py link man2/open.2       # 为同页的其他函数建立链接
   ```

`check` 会核对许可证声明、函数原型、代码示例和宏是否与原文一致，以及有没有超宽的行。没通过检查的译文放在 `rejected/`。脚本查不出意思是否译对，请对照原文通读一遍。

## 许可证

每一页沿用原文的许可证，声明保留在文件开头：

- 大多数页面使用 BSD 许可证。
- `malloc(3)` 使用 [APSL 1.1](LICENSES/APSL-1.1.txt)。
- `ed(1)` 的页面没有声明，按其源码使用 [BSD 2-Clause](LICENSES/BSD-2-Clause-ed.txt)。

本项目与 Apple 无关。
