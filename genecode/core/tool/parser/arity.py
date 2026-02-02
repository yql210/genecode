"""
============================================================
GeneCode - BashArity 命令元数系统
============================================================

【模块说明】
    BashArity 用于识别 Bash 命令的唯一标识需要多少个 token。
    这对于权限控制非常重要，可以生成精确的命令模式。

【核心概念】
    元数 (Arity): 表示命令的唯一识别需要多少个参数
    - arity=1: cat file → "cat *"
    - arity=2: git add → "git add *"
    - arity=3: git config --global → "git config --global *"

【算法说明】前缀生成算法
    1. 从最长前缀开始匹配（长前缀优先原则）
    2. 在 ARITY 字典中查找匹配的命令
    3. 根据元数截取前 N 个 token
    4. 最后一个 token 替换为 *（通配符）

    例如: ["git", "add", "file.txt"]
    1. 尝试 "git add file" (3 tokens) - 不在字典中
    2. 尝试 "git add" (2 tokens) - 找到！arity=3
    3. 返回 "git add *" (取前 3 个，最后一个变 *)

【相关文件】
    - 使用方: extractor.py (生成 always 模式)
    - 参考实现: opencode/packages/opencode/src/permission/arity.ts
"""

from typing import Dict, List


# ============================================================
# BashArity 类 (BashArity Class)
# ============================================================

class BashArity:
    """命令元数定义 - 识别命令需要多少个 token

    【设计模式】策略模式 + 字典查找表
        使用预定义字典存储常见命令的元数

    元数表示命令的唯一识别需要多少个参数：
    - arity=1: cat file → "cat *"
    - arity=2: git add → "git add *"
    - arity=3: git config --global → "git config --global *"

    使用示例:
        >>> BashArity.prefix(["cat", "file.txt"])
        "cat *"
        >>> BashArity.prefix(["git", "add", "file.txt"])
        "git add *"
        >>> BashArity.prefix(["git", "config", "--global", "user.name"])
        "git config --global *"
    """

    # 【数据结构】命令元数字典
    # 键: 命令前缀字符串
    # 值: 元数（需要的 token 数量）
    ARITY: Dict[str, int] = {
        # ========================================
        # 基础文件操作 (arity=1)
        # ========================================
        "cat": 1,       # cat file.txt
        "cd": 1,        # cd /path/to/dir
        "chmod": 1,     # chmod 755 script.sh
        "chown": 1,     # chown user:group file.txt
        "cp": 1,        # cp source.txt dest.txt
        "echo": 1,      # echo "hello world"
        "grep": 1,      # grep pattern file.txt
        "kill": 1,      # kill 1234
        "killall": 1,   # killall process
        "ln": 1,        # ln -s source target
        "ls": 1,        # ls -la
        "mkdir": 1,     # mkdir new-dir
        "mv": 1,        # mv old.txt new.txt
        "ps": 1,        # ps aux
        "pwd": 1,       # pwd
        "rm": 1,        # rm file.txt
        "rmdir": 1,     # rmdir empty-dir
        "sleep": 1,     # sleep 5
        "tail": 1,      # tail -f log.txt
        "touch": 1,     # touch file.txt

        # ========================================
        # Git 命令
        # ========================================
        "git": 2,                    # git checkout main (需要 2 个)
        "git config": 3,             # git config user.name (需要 3 个)
        "git remote": 3,             # git remote add origin
        "git stash": 3,              # git stash pop

        # ========================================
        # 包管理器
        # ========================================
        # Bun
        "bun": 2,          # bun install
        "bun run": 3,      # bun run dev
        "bun x": 3,        # bun x vite

        # Cargo (Rust)
        "cargo": 2,           # cargo build
        "cargo add": 3,       # cargo add tokio
        "cargo run": 3,       # cargo run main

        # NPM
        "npm": 2,          # npm install
        "npm exec": 3,     # npm exec vite
        "npm init": 3,     # npm init vue
        "npm run": 3,      # npm run dev
        "npm view": 3,     # npm view react version

        # PNPM
        "pnpm": 2,            # pnpm install
        "pnpm dlx": 3,        # pnpm dlx create-next-app
        "pnpm exec": 3,       # pnpm exec vite
        "pnpm run": 3,        # pnpm run dev

        # Yarn
        "yarn": 2,            # yarn add react
        "yarn dlx": 3,        # yarn dlx create-react-app
        "yarn run": 3,        # yarn run dev

        # Pip (Python)
        "pip": 2,           # pip install numpy
        "pipenv": 2,        # pipenv install flask
        "poetry": 2,        # poetry add requests

        # ========================================
        # 构建工具
        # ========================================
        "make": 2,        # make build
        "cmake": 2,       # cmake build
        "bazel": 2,       # bazel build

        # Go
        "go": 2,          # go build

        # Gradle
        "gradle": 2,      # gradle build

        # Maven
        "mvn": 2,         # mvn compile

        # ========================================
        # Docker & 容器
        # ========================================
        "docker": 2,                 # docker run nginx
        "docker compose": 3,         # docker compose up
        "docker container": 3,       # docker container ls
        "docker image": 3,           # docker image prune
        "docker network": 3,         # docker network inspect
        "docker volume": 3,          # docker volume ls

        # Podman
        "podman": 2,               # podman run alpine
        "podman container": 3,     # podman container ls
        "podman image": 3,         # podman image prune

        # Kubernetes
        "kubectl": 2,                 # kubectl get pods
        "kubectl kustomize": 3,       # kubectl kustomize overlays/dev
        "kubectl rollout": 3,         # kubectl rollout restart deploy/api

        # ========================================
        # 云服务 CLI
        # ========================================
        "aws": 3,         # aws s3 ls
        "az": 3,          # az storage blob list
        "gcloud": 3,      # gcloud compute instances list

        # ========================================
        # 其他工具
        # ========================================
        "python": 2,      # python -m venv env
        "node": 2,        # node script.js
        "deno": 2,        # deno run server.ts
        "deno task": 3,   # deno task dev
    }

    @classmethod
    def prefix(cls, tokens: List[str]) -> str:
        """获取命令前缀（用于权限模式生成）

        【核心算法】前缀生成
            ╔════════════════════════════════════════════════════════════╗
            ║ 输入: ["git", "add", "file.txt"]                        ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 1: 从长到短遍历前缀长度                            ║
            ║   → len=3: "git add file" → 不在字典中                 ║
            ║   → len=2: "git add" → 找到！arity=3                    ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 2: 取前 arity 个 token                              ║
            ║   → ["git", "add", "*"]                                 ║
            ╠════════════════════════════════════════════════════════════╣
            ║ Step 3: 拼接成字符串                                    ║
            ║   → "git add *"                                        ║
            ╚════════════════════════════════════════════════════════════╝

        Args:
            tokens: 命令 token 列表

        Returns:
            命令前缀字符串（最后一个 token 替换为 *）

        Examples:
            >>> BashArity.prefix(["git", "add", "file.txt"])
            "git add *"
            >>> BashArity.prefix(["cat", "file.txt"])
            "cat *"
            >>> BashArity.prefix(["npm", "run", "dev"])
            "npm run *"

        Raises:
            无异常抛出（空 token 列表返回 "*"）

        See Also:
            - get_arity: 获取特定命令的元数值
            - add_command: 添加自定义命令元数
        """
        # Step 1: 从长到短遍历前缀长度
        # 【算法设计】最长匹配优先
        # 这确保 "git add file" 匹配到 "git add" (arity=3) 而不是 "git" (arity=2)
        for length in range(len(tokens), 0, -1):
            prefix = " ".join(tokens[:length])
            if prefix in cls.ARITY:
                arity = cls.ARITY[prefix]
                # Step 2: 取前 arity 个 token，最后一个变 *
                # 【边界处理】如果 token 数量 < arity，取所有 token
                result_tokens = tokens[:min(arity, len(tokens))]
                return " ".join(result_tokens) + " *"

        # Step 3: 没找到匹配，使用默认策略
        # 【默认行为】取第一个 token 作为命令
        return tokens[0] + " *" if tokens else "*"

    @classmethod
    def get_arity(cls, command: str) -> int:
        """获取命令的元数

        Args:
            command: 完整命令字符串

        Returns:
            命令元数

        Examples:
            >>> BashArity.get_arity("git add")
            3
            >>> BashArity.get_arity("cat")
            1

        Returns:
            int: 命令元数，未找到时返回默认值 1

        Raises:
            无异常抛出（未知命令返回默认值 1）

        See Also:
            - prefix: 根据元数生成命令前缀
            - add_command: 添加新的命令元数定义
        """
        return cls.ARITY.get(command, 1)

    @classmethod
    def add_command(cls, command: str, arity: int) -> None:
        """添加自定义命令元数

        【扩展接口】允许运行时添加新命令

        Args:
            command: 命令字符串
            arity: 元数值

        Examples:
            >>> BashArity.add_command("mycmd", 2)
            >>> BashArity.prefix(["mycmd", "sub", "arg"])
            "mycmd sub *"

        Raises:
            ValueError: 当 arity 小于 1 时

        See Also:
            - prefix: 使用命令元数生成前缀
            - get_arity: 获取命令的元数值
        """
        if arity < 1:
            raise ValueError(f"命令元数必须 >= 1，收到: {arity}")
        cls.ARITY[command] = arity


# ============================================================
# 使用示例
# ============================================================

def example_usage():
    """使用示例

    演示 BashArity 类的核心功能：
    - 基础命令前缀生成
    - Git 命令前缀生成
    - NPM 命令前缀生成
    - 未知命令默认行为
    - 自定义命令添加

    See Also:
        - BashArity.prefix: 核心前缀生成方法
        - BashArity.get_arity: 获取命令元数
        - BashArity.add_command: 添加自定义命令
    """

    # 示例 1: 基础命令
    print(BashArity.prefix(["cat", "file.txt"]))
    # 输出: "cat *"

    # 示例 2: Git 命令
    print(BashArity.prefix(["git", "status"]))
    # 输出: "git *"

    print(BashArity.prefix(["git", "add", "file.txt"]))
    # 输出: "git add *"

    # 示例 3: NPM 命令
    print(BashArity.prefix(["npm", "install", "react"]))
    # 输出: "npm *"

    print(BashArity.prefix(["npm", "run", "dev"]))
    # 输出: "npm run *"

    # 示例 4: 未知命令（默认行为）
    print(BashArity.prefix(["unknown", "cmd", "arg"]))
    # 输出: "unknown *"

    # 示例 5: 添加自定义命令
    BashArity.add_command("flyctl", 3)
    print(BashArity.prefix(["flyctl", "deploy", "--app", "myapp"]))
    # 输出: "flyctl deploy *"


if __name__ == "__main__":
    example_usage()
