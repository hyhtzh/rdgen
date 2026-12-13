#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mac 管理端专用补丁：从授权详情弹窗移除「生成客户端」按钮。

Windows 版保留该按钮（生成 Windows 员工端安装包）；macOS 不生成安装包，
故 Mac workflow 在 Apply client UI 之后调用本脚本把按钮删掉。

用法: python3 patch_mac_no_gen.py <src_root>
幂等：找不到锚点视为已移除，打印 SKIP 并正常退出（不 fail 构建）。
"""
import os
import sys

# 需删除的按钮块（含前导注释行）。精确匹配 client_home_page.dart 中的原文。
BUTTON_BLOCK = """        // 【HyDesk】2026-11-22：生成客户端安装包（管理端激活后可用）。
        TextButton.icon(
          onPressed: _genBusy ? null : _generateClient,
          icon: const Icon(Icons.download_outlined, size: 15),
          label: const Text('生成客户端',
              style: TextStyle(fontSize: 13.5, color: _C.blue)),
        ),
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
    if BUTTON_BLOCK in src:
        out = src.replace(BUTTON_BLOCK, '', 1)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
        print('PATCHED', path, 'removed gen-client button')
    else:
        # 按钮块已不存在：文件里仍可能保留 _generateClient 函数/注释里的
        # 「生成客户端」字样（不被调用，无害），视为已移除，幂等跳过。
        print('SKIP already removed', path)


def main():
    if len(sys.argv) < 2:
        raise SystemExit('usage: patch_mac_no_gen.py <src_root>')
    root = sys.argv[1]
    for rel in TARGETS:
        patch_file(os.path.join(root, rel))
    print('PATCH_MAC_NO_GEN_DONE')


if __name__ == '__main__':
    main()
