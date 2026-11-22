"""Interactive & visual CLI UI utilities for Gemma-4 Developer Agent.

Provides zero-dependency ANSI color styling, Unicode progress bars, cards,
diagnostic boxes, and educational badges to make CLI outputs delightful,
fun, and effortless to understand and diagnose.
"""

from __future__ import annotations

import os
import sys
import time

# Auto-detect terminal color capability
SUPPORTS_COLOR = (
    hasattr(sys.stdout, "isatty")
    and sys.stdout.isatty()
    and os.environ.get("TERM", "") != "dumb"
) or os.environ.get("FORCE_COLOR") == "1"

# ANSI color codes
RESET = "\033[0m" if SUPPORTS_COLOR else ""
BOLD = "\033[1m" if SUPPORTS_COLOR else ""
DIM = "\033[2m" if SUPPORTS_COLOR else ""
ITALIC = "\033[3m" if SUPPORTS_COLOR else ""

# Foreground colors
BLACK = "\033[30m" if SUPPORTS_COLOR else ""
RED = "\033[31m" if SUPPORTS_COLOR else ""
GREEN = "\033[32m" if SUPPORTS_COLOR else ""
YELLOW = "\033[33m" if SUPPORTS_COLOR else ""
BLUE = "\033[34m" if SUPPORTS_COLOR else ""
MAGENTA = "\033[35m" if SUPPORTS_COLOR else ""
CYAN = "\033[36m" if SUPPORTS_COLOR else ""
WHITE = "\033[37m" if SUPPORTS_COLOR else ""

# Bright foreground colors
BRIGHT_GREEN = "\033[92m" if SUPPORTS_COLOR else ""
BRIGHT_YELLOW = "\033[93m" if SUPPORTS_COLOR else ""
BRIGHT_BLUE = "\033[94m" if SUPPORTS_COLOR else ""
BRIGHT_MAGENTA = "\033[95m" if SUPPORTS_COLOR else ""
BRIGHT_CYAN = "\033[96m" if SUPPORTS_COLOR else ""


def style(text: str, fg: str = "", bold: bool = False, dim: bool = False) -> str:
    """Style text with ANSI colors and font modifiers."""
    if not SUPPORTS_COLOR:
        return text
    prefix = ""
    if bold:
        prefix += BOLD
    if dim:
        prefix += DIM
    if fg:
        prefix += fg
    return f"{prefix}{text}{RESET}"


def progress_bar(
    current: int,
    total: int,
    width: int = 24,
    prefix: str = "",
    suffix: str = "",
    fill: str = "█",
    empty: str = "░",
    color_name: str = "green",
) -> str:
    """Render a smooth Unicode visual progress bar string.
    
    Example: [████████████████░░░░░░░░] 66.7% (50/75)
    """
    if total <= 0:
        ratio = 1.0
    else:
        ratio = min(1.0, max(0.0, current / total))

    filled_len = int(width * ratio)
    empty_len = width - filled_len

    fg_map = {
        "green": BRIGHT_GREEN,
        "cyan": BRIGHT_CYAN,
        "yellow": BRIGHT_YELLOW,
        "magenta": BRIGHT_MAGENTA,
        "blue": BRIGHT_BLUE,
    }
    fg = fg_map.get(color_name, BRIGHT_GREEN)

    bar = f"{fg}{fill * filled_len}{RESET}{DIM}{empty * empty_len}{RESET}"
    pct = f"{ratio * 100:>5.1f}%"
    count = f"({current}/{total})"

    parts = []
    if prefix:
        parts.append(f"{BOLD}{prefix}{RESET}")
    parts.append(f"[{bar}]")
    parts.append(f"{fg}{BOLD}{pct}{RESET}")
    parts.append(f"{DIM}{count}{RESET}")
    if suffix:
        parts.append(suffix)

    return " ".join(parts)


def badge(text: str, level: str = "ok") -> str:
    """Generate friendly, pedagogical status badges without harsh tags.
    
    Levels:
    - 'ok' / 'success': ✨ Verified / Ready
    - 'info' / 'tip': 💡 Insight
    - 'notice': 📋 Notice
    - 'diagnostic' / 'review': 🔍 Diagnostic
    - 'pending': ⏳ In Progress
    """
    if level in ("ok", "success"):
        return f"{BRIGHT_GREEN}{BOLD}✨ {text}{RESET}"
    if level in ("info", "tip"):
        return f"{BRIGHT_CYAN}{BOLD}💡 {text}{RESET}"
    if level in ("notice", "advisory"):
        return f"{BRIGHT_BLUE}{BOLD}📋 {text}{RESET}"
    if level in ("diagnostic", "review", "attention"):
        return f"{BRIGHT_YELLOW}{BOLD}🔍 {text}{RESET}"
    if level in ("pending", "wait"):
        return f"{BRIGHT_MAGENTA}{BOLD}⏳ {text}{RESET}"
    return f"{BOLD}{text}{RESET}"


def box(
    title: str,
    lines: list[str],
    width: int = 68,
    style_color: str = "cyan",
    icon: str = "🚀",
) -> str:
    """Render a clean Unicode card/box with rounded corners.
    
    ╭────────────────────────────────────────────────────────────╮
    │ 🚀 Title                                                   │
    ├────────────────────────────────────────────────────────────┤
    │ Content line 1                                             │
    ╰────────────────────────────────────────────────────────────╯
    """
    fg_map = {
        "cyan": CYAN,
        "green": GREEN,
        "yellow": YELLOW,
        "magenta": MAGENTA,
        "blue": BLUE,
    }
    fg = fg_map.get(style_color, CYAN)

    inner_w = width - 4
    top_title = f" {icon} {title} "
    top_line = f"{fg}╭─{RESET}{BOLD}{top_title}{RESET}{fg}{'─' * max(0, width - len(top_title) - 3)}╮{RESET}"
    bot_line = f"{fg}╰{'─' * (width - 2)}╯{RESET}"

    out = [top_line]
    for line in lines:
        # Strip simple ANSI for padding length calculation
        plain = line
        if SUPPORTS_COLOR:
            import re
            plain = re.sub(r"\033\[[0-9;]*m", "", line)
        pad = max(0, inner_w - len(plain))
        out.append(f"{fg}│{RESET}  {line}{' ' * pad}{fg}│{RESET}")
    out.append(bot_line)
    return "\n".join(out)


def metric_pill(label: str, value: str, color_name: str = "cyan") -> str:
    """Render a stylish metric pill, e.g. [Budget: 11.25h]."""
    fg_map = {
        "cyan": BRIGHT_CYAN,
        "green": BRIGHT_GREEN,
        "yellow": BRIGHT_YELLOW,
        "magenta": BRIGHT_MAGENTA,
    }
    fg = fg_map.get(color_name, BRIGHT_CYAN)
    return f"{DIM}[{RESET}{BOLD}{label}: {RESET}{fg}{value}{RESET}{DIM}]{RESET}"
