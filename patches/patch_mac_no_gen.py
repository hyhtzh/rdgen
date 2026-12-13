#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mac 管理端专用补丁：放开「生成客户端」按钮的平台限制。

背景：公共补丁 client_home_page.dart 里的 _generateClient() 有一段
  if (!io.Platform.isWindows) { 提示「仅支持 Windows」并 return }
使 macOS 上点击按钮被拦截。Mac 管理端需要生成 **Windows 员工端**
安装包（exe + 一键安装.bat），与 Windows 版行为完全一致，故在 Mac
workflow 里把这段平台拦截删掉，保留按钮与完整生成流程。

用法: python3 patch_mac_no_gen.py <src_root>
幂等：找不到锚点视为已放开，打印 SKIP 并正常退出。
"""
import os
import sys

# 需删除的平台拦截块（精确匹配原文，含首尾大括号与注释缩进）
GUARD_BLOCK = """    if (!io.Platform.isWindows) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
          content: Text('生成客户端安装包仅支持 Windows'),
          duration: Duration(seconds: 3)));
      return;
    }

"""

# 同时处理这两个可能出现的位置（macOS workflow 会下载到两处）
TARGETS = [
    'flutter/lib/desktop/pages/client_home_page.dart',
    'ui/client_home_page.dart',
]


def patch_file(path):
    if not os.path.isfile(path):
        print('SKIP missing', path)
        return
    with open(path, 'r', encoding='utf-8') as f:
        src = f.read()
    if GUARD_BLOCK in src:
        out = src.replace(GUARD_BLOCK, '', 1)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
        print('PATCHED', path, 'removed Windows-only guard')
    elif '生成客户端安装包仅支持 Windows' not in src:
        print('SKIP already unblocked', path)
    else:
        print('WARN anchor mismatch (guard text present but block not exact):', path)


def main():
    if len(sys.argv) < 2:
        raise SystemExit('usage: patch_mac_no_gen.py <src_root>')
    root = sys.argv[1]
    for rel in TARGETS:
        patch_file(os.path.join(root, rel))
    print('PATCH_MAC_NO_GEN_DONE')


if __name__ == '__main__':
    main()
