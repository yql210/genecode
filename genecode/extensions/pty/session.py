"""
============================================================
PTY 会话封装 (PTY Session)
============================================================

【技术点】伪终端 (Pseudo-Terminal)
    PTY 是一对虚拟设备：主设备 (master) 和从设备 (slave)。

    【工作原理】
        - 主设备：应用程序（我们）读写
        - 从设备：子进程将其作为终端（/dev/tty）

    【为什么需要 PTY】
        某些命令（如 vim、git rebase -i）需要真正的终端环境。
        普通的管道无法提供这些功能。

【技术点】ptyprocess 库
    ptyprocess 是跨平台的 PTY 操作库。
    安装: pip install ptyprocess

    【核心功能】
        - PtyProcess.spawn(): 启动带 PTY 的进程
        - read(): 读取输出（阻塞）
        - write(): 写入输入
        - isalive(): 检查进程是否存活

【架构说明】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                        PTY 工作原理                               ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║                                                                 ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                   应用程序                                │   ║
    ║   │                   (PTYSession)                          │   ║
    ║   │  ┌─────────────────────────────────────────────────┐   │   ║
    ║   │  │  write("vim file.py")                            │   │   ║
    ║   │  │  read()  → 读取输出                               │   │   ║
    ║   │  └─────────────────────────────────────────────────┘   │   ║
    ║   └──────────────────────┬──────────────────────────────────┘   ║
    ║                          │ write/read                        ║
    ║                          ▼                                     ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                  PTY 主设备                              │   ║
    ║   │                  (ptyprocess)                           │   ║
    ║   └──────────────────────┬──────────────────────────────────┘   ║
    ║                          │ pseudo-terminal                   ║
    ║                          ▼                                     ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │                  PTY 从设备                              │   ║
    ║   │             (/dev/tty for subprocess)                   │   ║
    ║   └──────────────────────┬──────────────────────────────────┘   ║
    ║                          │ stdin/stdout/stderr              ║
    ║                          ▼                                     ║
    ║   ┌─────────────────────────────────────────────────────────┐   ║
    ║   │              子进程 (vim/git/等)                        │   ║
    ║   │           认为自己在真正的终端中                        │   ║
    ║   └─────────────────────────────────────────────────────────┘   ║
    ║                                                                 ║
    ╚═══════════════════════════════════════════════════════════════════╝

【执行流程】
    ╔═══════════════════════════════════════════════════════════════════╗
    ║ Step 1: spawn(command)  启动进程                                  ║
    ║   → ptyprocess.PtyProcess.spawn(command)                        ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 2: read_output()  读取输出（流式）                           ║
    ║   → for chunk in session.read_output():                          ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 3: write_input(data)  写入输入                               ║
    ║   → session.write_input("vim command\\n")                        ║
    ╠═══════════════════════════════════════════════════════════════════╣
    ║ Step 4: close()  关闭会话                                         ║
    ║   → session.close()                                              ║
    ╚═══════════════════════════════════════════════════════════════════╝

【功能】
    - 启动带 PTY 的子进程
    - 流式读取输出
    - 写入输入
    - 检查进程状态
    - 关闭会话

【使用示例】
    >>> from genecode.extensions.pty import PTYSession
    >>>
    >>> # 创建会话
    >>> session = PTYSession("vim file.py")
    >>> await session.start()
    >>>
    >>> # 读取输出
    >>> async for chunk in session.read_output():
    ...     print(chunk, end="")
    ...     if "VIM" in chunk:
    ...         break
    >>>
    >>> # 写入命令
    >>> session.write_input(":q\\n")
    >>>
    >>> # 关闭会话
    >>> await session.close()

【相关文件】
    - PTYManager: genecode/extensions/pty/manager.py
    - 单元测试: tests/extensions/test_pty.py
"""

from __future__ import annotations

import asyncio
from typing import AsyncIterator, List, Optional

# PTY 进程封装
try:
    import ptyprocess
    PTY_AVAILABLE = True
except ImportError:
    PTY_AVAILABLE = False


class PTYSession:
    """PTY 会话封装

    【设计模式】外观模式 (Facade Pattern)
        简化 ptyprocess 的使用，隐藏复杂的 PTY 操作细节。

    【设计模式】模板方法模式 (Template Method Pattern)
        定义会话的生命周期流程，具体读写操作由方法实现。

    【生命周期】
        start() → write()/read() → close()

    Args:
        command: 要执行的命令字符串（如 "vim file.py"）
        env: 环境变量字典（可选）
        cwd: 工作目录（可选）

    Attributes:
        command: 命令字符串
        env: 环境变量
        cwd: 工作目录
        process: ptyprocess.PtyProcess 实例

    Examples:
        >>> session = PTYSession("vim main.py")
        >>> await session.start()
        >>> async for output in session.read_output():
        ...     print(output)
        >>> await session.close()
    """

    def __init__(
        self,
        command: str,
        env: Optional[dict] = None,
        cwd: Optional[str] = None
    ) -> None:
        """初始化 PTY 会话

        Args:
            command: 要执行的命令字符串
            env: 环境变量（可选）
            cwd: 工作目录（可选）

        Raises:
            ImportError: ptyprocess 未安装
        """
        if not PTY_AVAILABLE:
            raise ImportError(
                "ptyprocess 库未安装。请运行: pip install ptyprocess"
            )

        self.command: str = command
        self.env: Optional[dict] = env
        self.cwd: Optional[str] = cwd
        self.process: Optional[ptyprocess.PtyProcess] = None

    async def start(self) -> None:
        """启动 PTY 进程

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 解析命令参数                                          ║
            ║   → 将命令字符串拆分为参数列表                               ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 使用 asyncio.to_thread 启动进程                         ║
            ║   → 在单独的线程中执行阻塞的 spawn 操作                      ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 设置非阻塞读取                                        ║
            ║   → process.read_nonblocking = True                           ║
            ╚═══════════════════════════════════════════════════════════════════╝

        【技术点】异步包装
            使用 asyncio.to_thread() 将阻塞的 spawn 操作
            包装为异步函数，避免阻塞事件循环。

        Raises:
            RuntimeError: 进程已启动
            OSError: 启动失败

        Examples:
            >>> await session.start()
        """
        if self.process is not None:
            raise RuntimeError("PTY 进程已启动")

        # 在线程中执行阻塞的 spawn 操作
        self.process = await asyncio.to_thread(
            self._spawn_process
        )

    def _spawn_process(self) -> ptyprocess.PtyProcess:
        """在后台线程中启动进程

        【技术点】命令解析
            简单的空格分割，不支持引号和转义。
            生产环境可考虑使用 shlex.split()。

        Returns:
            PtyProcess 实例
        """
        # 解析命令参数
        import shlex
        args = shlex.split(self.command)

        # 启动进程
        process = ptyprocess.PtyProcess.spawn(
            args,
            env=self.env,
            cwd=self.cwd,
            echo=False  # 不回显输入
        )

        # 设置非阻塞读取
        process.read_nonblocking = True

        return process

    async def read_output(
        self,
        timeout: float = 0.1
    ) -> AsyncIterator[str]:
        """读取输出流

        【技术点】非阻塞读取
            使用 read_nonblocking() 以超时方式读取，
            避免阻塞事件循环。

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ while process.isalive():                                    ║
            ║   → chunk = await asyncio.to_thread(                        ║
            ║         process.read_nonblocking, 1024, timeout)             ║
            ║   → if chunk: yield chunk.decode("utf-8", errors="ignore")    ║
            ║   → else: await asyncio.sleep(0.01)  # 短暂休眠               ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            timeout: 每次读取的超时时间（秒）

        Yields:
            输出字符串片段

        Raises:
            RuntimeError: 进程未启动

        Examples:
            >>> async for chunk in session.read_output():
            ...     print(chunk, end="")
        """
        if self.process is None:
            raise RuntimeError("PTY 进程未启动")

        while self.process.isalive():
            # 在线程中读取
            chunk = await asyncio.to_thread(
                self.process.read_nonblocking,
                4096,  # 读取最多 4KB
                timeout
            )

            if chunk:
                yield chunk.decode("utf-8", errors="ignore")
            else:
                # 没有数据时短暂休眠，避免空转
                await asyncio.sleep(0.01)

        # 读取剩余输出
        remaining = self.process.read()
        if remaining:
            yield remaining.decode("utf-8", errors="ignore")

    def write_input(self, data: str) -> None:
        """写入输入

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ 输入: "vim command\\n"                                         ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 1: 编码为字节                                             ║
            ║   → bytes_data = data.encode('utf-8')                         ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 写入 PTY                                              ║
            ║   → self.process.write(bytes_data)                            ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Args:
            data: 要写入的字符串

        Raises:
            RuntimeError: 进程未启动

        Examples:
            >>> session.write_input(":q\\n")
            >>> session.write_input("hello world\\n")
        """
        if self.process is None:
            raise RuntimeError("PTY 进程未启动")

        self.process.write(data.encode('utf-8'))

    def is_alive(self) -> bool:
        """检查进程是否存活

        Returns:
            进程是否存活

        Examples:
            >>> if session.is_alive():
            ...     print("进程仍在运行")
        """
        return self.process is not None and self.process.isalive()

    def send_signal(self, sig: int) -> None:
        """发送信号到进程

        【技术点】进程信号
            常用信号：
            - 2 (SIGINT): Ctrl+C
            - 9 (SIGKILL): 强制终止
            - 15 (SIGTERM): 优雅终止

        Args:
            sig: 信号编号

        Examples:
            >>> import signal
            >>> session.send_signal(signal.SIGINT)  # 发送 Ctrl+C
        """
        if self.process is None:
            raise RuntimeError("PTY 进程未启动")

        self.process.kill(sig)

    def get_exit_status(self) -> Optional[int]:
        """获取进程退出状态

        Returns:
            退出码，如果进程仍在运行则返回 None

        Examples:
            >>> status = session.get_exit_status()
            >>> if status is not None:
            ...     print(f"进程退出，状态码: {status}")
        """
        if self.process is None:
            return None

        if self.process.isalive():
            return None

        return self.process.exitstatus

    async def close(self) -> None:
        """关闭 PTY 会话

        【执行流程】
            ╔═══════════════════════════════════════════════════════════════════╗
            ║ Step 1: 检查进程状态                                          ║
            ║   → if not is_alive(): return                               ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 2: 尝试优雅终止                                          ║
            ║   → process.terminate()                                      ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 3: 等待进程结束                                          ║
            ║   → await asyncio.to_thread(process.wait, timeout=2)          ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 4: 强制终止（如果超时）                                  ║
            ║   → process.isalive(): process.kill()                        ║
            ╠═══════════════════════════════════════════════════════════════════╣
            ║ Step 5: 清理状态                                              ║
            ║   → self.process = None                                       ║
            ╚═══════════════════════════════════════════════════════════════════╝

        Examples:
            >>> await session.close()
        """
        if self.process is None:
            return

        if not self.process.isalive():
            self.process = None
            return

        try:
            # 尝试优雅终止
            self.process.terminate()

            # 等待最多 2 秒
            await asyncio.to_thread(
                self.process.wait,
                timeout=2
            )

        except Exception:
            # 强制终止
            if self.process.isalive():
                self.process.kill()
                await asyncio.to_thread(
                    self.process.wait,
                    timeout=1
                )

        finally:
            self.process = None


# ============================================================
# PTY 工具类 (PTY Utility)
# ============================================================

class PTYCommand:
    """PTY 命令构建器

    【设计模式】建造者模式 (Builder Pattern)
        简化复杂 PTY 命令的构建。

    Examples:
        >>> cmd = PTYCommand("vim")
        >>> cmd.arg("main.py").arg("+10")
        >>> session = PTYSession(cmd.build())
        >>> await session.start()
    """

    def __init__(self, program: str):
        """初始化命令构建器

        Args:
            program: 程序名称
        """
        self.program = program
        self.args: List[str] = []

    def arg(self, value: str) -> "PTYCommand":
        """添加参数

        Args:
            value: 参数值

        Returns:
            self，支持链式调用
        """
        self.args.append(value)
        return self

    def build(self) -> str:
        """构建命令字符串

        Returns:
            完整的命令字符串

        Examples:
            >>> PTYCommand("vim").arg("file.py").arg("+10").build()
            'vim file.py +10'
        """
        parts = [self.program] + self.args
        return " ".join(parts)


__all__ = [
    "PTYSession",
    "PTYCommand",
    "PTY_AVAILABLE",
]
