#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Windows 管理端主界面按设计稿（hydesk-main-ui.html / 截图）精确对齐。

只改 client_home_page.dart 的视觉层：配色、标题栏、顶部双栏、连接按钮、
工具条标签与右侧三键、搜索行、设备行、状态栏、默认列表视图。
不触碰任何功能回调、授权/门禁逻辑与下发配置；锚点严格唯一且幂等。

用法: python patch_win_ui_align.py <client_home_page.dart 所在目录 或 文件>
"""

import os
import sys


def rep(src, old, new, tag):
    n = src.count(old)
    if n == 0:
        return None  # 已应用
    if n != 1:
        raise SystemExit('UI_ALIGN FAILED %s: anchor matched %d times' % (tag, n))
    return src.replace(old, new, 1)


def patch(path):
    src = open(path, encoding='utf-8').read()
    orig = src
    hits = []

    def apply(old, new, tag):
        nonlocal src
        r = rep(src, old, new, tag)
        if r is not None:
            src = r
            hits.append(tag)

    # ---------- 1. Design Tokens 对齐 ----------
    apply(
        """class _C {
  static const blue = Color(0xFF2B7CF6);
  static const red = Color(0xFFE23B3B);
  static const teal = Color(0xFF12A0A8);
  static const green = Color(0xFF16A34A);
  static const dark = Color(0xFF334155);
  static const text = Color(0xFF333333);
  static const sub = Color(0xFF7A7A7A);
  static const line = Color(0xFFE7E7E7);
  static const warnBg = Color(0xFFFFF8E1);
  static const warnText = Color(0xFF6B5900);
  static const warnIcon = Color(0xFFB79A2E);
  static const titleBg = Color(0xFFFFFFFF);
  static const hover = Color(0xFFF5F8FD);
}""",
        """class _C {
  static const blue = Color(0xFF2B7CF6);
  static const blueSoft = Color(0xFFE8F1FF);
  static const inputBg = Color(0xFFF7F9FC);
  static const borderStrong = Color(0xFFD3DBE8);
  static const red = Color(0xFFE23B3B);
  static const teal = Color(0xFF0D9488);
  static const green = Color(0xFF16A34A);
  static const greenSoft = Color(0xFFE6F8ED);
  static const dark = Color(0xFF1B2433);
  static const text = Color(0xFF1B2433);
  static const sub = Color(0xFF5B6980);
  static const muted = Color(0xFF93A0B4);
  static const line = Color(0xFFE4E9F1);
  static const appBg = Color(0xFFF4F6FA);
  static const warnBg = Color(0xFFFFF5E5);
  static const warnText = Color(0xFFD97706);
  static const warnIcon = Color(0xFFD97706);
  static const titleBg = Color(0xFFFFFFFF);
  static const hover = Color(0xFFEAF1FD);
}""",
        'tokens')

    apply(
        'Color peerStatusColor(Peer p) =>\n'
        '    p.online ? const Color(0xFF3DBE5B) : const Color(0xFFE23B3B);',
        'Color peerStatusColor(Peer p) =>\n'
        '    p.online ? const Color(0xFF16A34A) : const Color(0xFF93A0B4);',
        'peer-status-color')

    # 默认列表视图（截图为列表）
    apply('  bool _grid = true; // 2026-11-21：默认网格视图（用户要求）',
          '  bool _grid = false; // 设计稿默认列表视图，工具条可切换网格',
          'default-list')

    # 全屏状态字段
    if 'bool _isFullScreen = false;' not in src:
        apply('  bool _showSearch = true;',
              '  bool _showSearch = true;\n'
              '  bool _isFullScreen = false;',
              'fullscreen-field')

    # ---------- 2. 主页面容器：设备区浅灰底 ----------
    apply(
        """                Expanded(
                  child: _tab == 2
                      ? AddressBookView(
                          query: _searchController.text,
                          onConnect: (id) => _connectFromAddressBook(id),
                        )
                      : _buildPeerArea(),
                ),""",
        """                Expanded(
                  child: Container(
                    color: _C.appBg,
                    child: _tab == 2
                        ? AddressBookView(
                            query: _searchController.text,
                            onConnect: (id) => _connectFromAddressBook(id),
                          )
                        : _buildPeerArea(),
                  ),
                ),""",
        'peer-area-bg')

    # ---------- 3. 标题栏：40px + 管理端标识 + 主题/全屏/最大化/关闭 ----------
    apply(
        """      child: Container(
        height: 32,
        color: _C.titleBg,
        child: Row(
          children: [
            const SizedBox(width: 10),
            // 品牌图标（内嵌 PNG）。以前这里是 Icons.desktop_windows 的蓝方块
            ClipRRect(
              borderRadius: BorderRadius.circular(3),
              child: brandLogo(16),
            ),
            const SizedBox(width: 8),
            Text(appName,
                style: const TextStyle(fontSize: 12, color: _C.text)),
            const Spacer(),
            _winButton(Icons.remove, () async {
              try {
                await windowManager.minimize();
              } catch (_) {}
            }, tooltip: '最小化'),
            _winButton(Icons.crop_square, _toggleMaximize,
                size: 12, tooltip: '最大化 / 还原'),
            _winButton(Icons.close, _closeWindow, tooltip: '关闭到托盘'),
            const SizedBox(width: 4),
          ],
        ),
      ),""",
        """      child: Container(
        height: 40,
        color: _C.titleBg,
        child: Row(
          children: [
            const SizedBox(width: 14),
            ClipRRect(
              borderRadius: BorderRadius.circular(6),
              child: brandLogo(22),
            ),
            const SizedBox(width: 8),
            Text(appName,
                style: const TextStyle(
                    fontSize: 13, fontWeight: FontWeight.w600, color: _C.text)),
            const SizedBox(width: 10),
            Container(width: 1, height: 16, color: _C.line),
            const SizedBox(width: 10),
            Container(
              width: 7,
              height: 7,
              decoration: const BoxDecoration(
                color: _C.green,
                shape: BoxShape.circle,
              ),
            ),
            const SizedBox(width: 6),
            const Text('管理端',
                style: TextStyle(fontSize: 12, color: _C.sub)),
            const Spacer(),
            _winButton(Icons.nightlight_round,
                () => showToast('当前为浅色主题'),
                size: 15, tooltip: '主题'),
            _winButton(
                _isFullScreen ? Icons.fullscreen_exit : Icons.fullscreen,
                _toggleFullScreen,
                size: 15,
                tooltip: '全屏'),
            _winButton(Icons.crop_square, _toggleMaximize,
                size: 13, tooltip: '最大化 / 还原'),
            _winButton(Icons.close, _closeWindow,
                size: 16, tooltip: '关闭到托盘'),
            const SizedBox(width: 8),
          ],
        ),
      ),""",
        'titlebar')

    if 'Future<void> _toggleFullScreen() async {' not in src:
        apply(
            """  Future<void> _toggleMaximize() async {""",
            """  Future<void> _toggleFullScreen() async {
    try {
      _isFullScreen = !_isFullScreen;
      await windowManager.setFullScreen(_isFullScreen);
      if (mounted) setState(() {});
    } catch (_) {}
  }

  Future<void> _toggleMaximize() async {""",
            'fullscreen-fn')

    apply(
        """    final btn = SizedBox(
      width: 34,
      height: 28,
      child: InkWell(
        onTap: onTap,
        child: Icon(icon, size: size, color: const Color(0xFF616161)),
      ),
    );""",
        """    final btn = SizedBox(
      width: 34,
      height: 28,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(7),
        child: Icon(icon, size: size, color: _C.sub),
      ),
    );""",
        'win-btn')

    # ---------- 4. 顶部双栏 ----------
    apply(
        """    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 14, 20, 16),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(width: 330, child: _buildLocalInfo()),
          const SizedBox(width: 44),
          Expanded(child: _buildConnectPane()),
        ],
      ),
    );""",
        """    return Container(
      decoration: const BoxDecoration(
        color: _C.titleBg,
        border: Border(bottom: BorderSide(color: _C.line)),
      ),
      padding: const EdgeInsets.fromLTRB(20, 16, 20, 18),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(width: 330, child: _buildLocalInfo()),
          const SizedBox(width: 32),
          Expanded(child: _buildConnectPane()),
        ],
      ),
    );""",
        'header')

    apply(
        """        const SizedBox(height: 6),
        _buildLocalIdCard(),
        const SizedBox(height: 10),
        _buildLicenseCard(),""",
        """        _buildLocalIdCard(),
        const SizedBox(height: 10),
        _buildLicenseCard(),""",
        'local-info')

    apply(
        """          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: const Color(0xFFF4F8FE),
            border: Border.all(color: _C.line),
            borderRadius: BorderRadius.circular(8),
          ),""",
        """          padding: const EdgeInsets.fromLTRB(13, 12, 13, 12),
          decoration: BoxDecoration(
            color: _C.blueSoft,
            border: Border.all(color: _C.line),
            borderRadius: BorderRadius.circular(8),
          ),""",
        'id-card-box')

    apply(
        """                style: const TextStyle(
                    fontSize: 17, fontWeight: FontWeight.w600, color: _C.blue),""",
        """                style: const TextStyle(
                    fontSize: 19,
                    fontWeight: FontWeight.w600,
                    letterSpacing: 1.1,
                    color: _C.blue),""",
        'id-card-num')

    apply(
        """                  const Text('验证码 ',
                      style: TextStyle(fontSize: 11.5, color: _C.sub)),
                  SelectableText(pwd,
                      style: const TextStyle(
                          fontSize: 13, color: _C.dark)),
                  const Spacer(),
                  IconButton(
                    tooltip: '刷新验证码',
                    icon: const Icon(Icons.refresh, size: 16, color: _C.blue),
                    onPressed: _refreshPwd,
                  ),""",
        """                  const Text('验证码 ',
                      style: TextStyle(fontSize: 12, color: _C.sub)),
                  SelectableText(pwd,
                      style: const TextStyle(fontSize: 13, color: _C.text)),
                  const Spacer(),
                  SizedBox(
                    width: 26,
                    height: 26,
                    child: InkWell(
                      onTap: _refreshPwd,
                      borderRadius: BorderRadius.circular(6),
                      child: const Icon(Icons.refresh,
                          size: 15, color: _C.blue),
                    ),
                  ),""",
        'id-card-pwd')

    apply(
        """              decoration: BoxDecoration(
                color: const Color(0xFFEDF7EE),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: const Color(0xFFCDEBD4)),
              ),
              child: Row(
                children: [
                  Container(
                    width: 4,
                    height: 34,
                    decoration: BoxDecoration(
                      color: const Color(0xFF2FA45C),
                      borderRadius: BorderRadius.circular(2),
                    ),
                  ),
                  const SizedBox(width: 10),""",
        """              decoration: BoxDecoration(
                color: _C.greenSoft,
                borderRadius: BorderRadius.circular(8),
                border: const Border(
                    left: BorderSide(color: _C.green, width: 4),
                    top: BorderSide(color: _C.line),
                    right: BorderSide(color: _C.line),
                    bottom: BorderSide(color: _C.line)),
              ),
              child: Row(
                children: [""",
        'license-card-box')

    apply(
        """                            const Icon(Icons.verified_outlined,
                                size: 15, color: Color(0xFF2FA45C)),""",
        """                            const Icon(Icons.verified_outlined,
                                size: 15, color: _C.green),""",
        'license-icon')

    apply(
        """                                      fontSize: 14,
                                      fontWeight: FontWeight.w500,
                                      color: Color(0xFF1E6B3C),""",
        """                                      fontSize: 13.5,
                                      fontWeight: FontWeight.w600,
                                      color: _C.green,""",
        'license-title-style')

    apply(
        """                                fontSize: 12,
                                color: Color(0xFF5C8A67),""",
        """                                fontSize: 11.5,
                                color: _C.sub,""",
        'license-sub-style')

    apply(
        """                      border: Border.all(color: const Color(0xFFCDEBD4)),
                    ),
                    child: const Text('详情',
                        style: TextStyle(
                            fontSize: 12.5,
                            color: Color(0xFF2FA45C),
                            fontWeight: FontWeight.w500)),""",
        """                      border: Border.all(color: _C.line),
                    ),
                    child: const Text('详情',
                        style: TextStyle(
                            fontSize: 12,
                            color: _C.green,
                            fontWeight: FontWeight.w600)),""",
        'license-chip')

    # ---------- 5. 连接区 ----------
    apply(
        """              style: TextStyle(
                fontSize: 19,
                fontWeight: FontWeight.w600,
                color: _C.text,
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        _buildIdField(),
        const SizedBox(height: 12),
        _buildButtonRow(),
        const SizedBox(height: 12),
        _buildWarning(),""",
        """              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.w600,
                color: _C.text,
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        _buildIdField(),
        const SizedBox(height: 12),
        _buildButtonRow(),
        const SizedBox(height: 11),
        _buildWarning(),""",
        'connect-pane')

    apply(
        """      height: 42,
      padding: const EdgeInsets.symmetric(horizontal: 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(
          color: focus ? _C.blue : const Color(0xFFD8D8D8),
          width: 1.4,
        ),
      ),""",
        """      height: 44,
      padding: const EdgeInsets.symmetric(horizontal: 12),
      decoration: BoxDecoration(
        color: _C.inputBg,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(
          color: focus ? _C.blue : _C.borderStrong,
          width: 1.4,
        ),
      ),""",
        'id-field-box')

    apply(
        """          style: const TextStyle(
              fontSize: 17, letterSpacing: 1.2, color: _C.text),
          decoration: const InputDecoration(
            isDense: true,
            border: InputBorder.none,
            hintText: '输入远程识别码',
            hintStyle: TextStyle(
                fontSize: 15, letterSpacing: 0, color: Color(0xFFB5B5B5)),
          ),""",
        """          style: const TextStyle(
              fontSize: 16, letterSpacing: 1.0, color: _C.text),
          decoration: const InputDecoration(
            isDense: true,
            border: InputBorder.none,
            hintText: '输入远程识别码',
            hintStyle: TextStyle(
                fontSize: 14, letterSpacing: 0, color: _C.muted),
          ),""",
        'id-field-text')

    apply(
        """        Expanded(flex: 88, child: _solidButton('屏幕墙', _C.blue, _openWall)),
        const SizedBox(width: 8),
        Expanded(flex: 76, child: _solidButton('查看', _C.teal, _connectViewOnly)),
        const SizedBox(width: 8),
        Expanded(flex: 76, child: _solidButton('控制', _C.green, _doConnect)),
        const SizedBox(width: 8),
        SizedBox(width: 44, height: 40, child: _buildMoreButton()),""",
        """        Expanded(flex: 90, child: _outlineButton('屏幕墙', _openWall)),
        const SizedBox(width: 8),
        Expanded(flex: 95, child: _solidButton('查看', _C.teal, _connectViewOnly)),
        const SizedBox(width: 8),
        Expanded(flex: 95, child: _solidButton('控制', _C.green, _doConnect)),
        const SizedBox(width: 8),
        SizedBox(width: 44, height: 38, child: _buildMoreButton()),""",
        'button-row')

    apply(
        """  Widget _solidButton(String label, Color color, VoidCallback onTap) {
    return SizedBox(
      height: 40,
      child: TextButton(
        onPressed: onTap,
        style: TextButton.styleFrom(
          backgroundColor: color,
          foregroundColor: Colors.white,
          padding: EdgeInsets.zero,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
        ),
        child: Text(label,
            style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500)),
      ),
    );
  }""",
        """  Widget _solidButton(String label, Color color, VoidCallback onTap) {
    return SizedBox(
      height: 38,
      child: TextButton(
        onPressed: onTap,
        style: TextButton.styleFrom(
          backgroundColor: color,
          foregroundColor: Colors.white,
          padding: EdgeInsets.zero,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
        child: Text(label,
            style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
      ),
    );
  }

  Widget _outlineButton(String label, VoidCallback onTap) {
    return SizedBox(
      height: 38,
      child: TextButton(
        onPressed: onTap,
        style: TextButton.styleFrom(
          backgroundColor: _C.titleBg,
          foregroundColor: _C.text,
          padding: EdgeInsets.zero,
          side: BorderSide(color: _C.borderStrong),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
        child: Text(label,
            style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
      ),
    );
  }""",
        'solid-button')

    apply(
        """        child: const Icon(Icons.keyboard_arrow_down,
            size: 20, color: Colors.white),""",
        """        child: const Icon(Icons.keyboard_arrow_down,
            size: 20, color: _C.titleBg),""",
        'more-icon')

    apply(
        """      padding: const EdgeInsets.fromLTRB(12, 9, 12, 9),
      decoration: BoxDecoration(
        color: _C.warnBg,
        borderRadius: BorderRadius.circular(6),
      ),""",
        """      padding: const EdgeInsets.fromLTRB(11, 8, 11, 8),
      decoration: BoxDecoration(
        color: _C.warnBg,
        borderRadius: BorderRadius.circular(8),
      ),""",
        'warn-box')

    apply(
        """                fontSize: 12,
                height: 1.65,""",
        """                fontSize: 11.5,
                height: 1.6,""",
        'warn-text')

    # ---------- 6. 工具条：图标 + 文字标签 + 右侧三键 ----------
    apply(
        """          const Spacer(),
          if (_tab == 2) ...[
            _plainToolIcon(Icons.add, '添加设备', _addAddressEntry),
            _plainToolIcon(Icons.post_add, '批量添加地址簿', _showBatchAbDialog),
            _plainToolIcon(Icons.search, '搜索', () {
              setState(() => _showSearch = !_showSearch);
            }, active: _showSearch),
          ] else ...[
            _plainToolIcon(
              Icons.search,
              '搜索',
              () => setState(() => _showSearch = !_showSearch),
              active: _showSearch,
            ),
            _plainToolIcon(Icons.post_add, '批量添加收藏', _showBatchFavDialog),
            _plainToolIcon(Icons.playlist_add_check, '批量', () {
              setState(() {
                _batch = !_batch;
                _batchSel.clear();
              });
            }, active: _batch),
            _plainToolIcon(Icons.refresh, '刷新', () {
              bind.mainLoadFavPeers();
              bind.mainLoadRecentPeers();
              _refreshLocalId();
            }),
            _plainToolIcon(
              _grid ? Icons.view_list_rounded : Icons.grid_on_rounded,
              _grid ? '列表' : '网格',
              () => setState(() => _grid = !_grid),
              active: _grid,
            ),
            _plainToolIcon(
              Icons.swap_vert,
              _asc ? '倒序' : '正序',
              () => setState(() => _asc = !_asc),
              active: !_asc,
            ),
          ],""",
        """          const Spacer(),
          if (_tab == 2)
            _headToolIcon(Icons.add, '添加设备', _addAddressEntry)
          else
            PopupMenuButton<String>(
              tooltip: '更多操作',
              padding: EdgeInsets.zero,
              icon: const Icon(Icons.add, size: 18, color: _C.sub),
              onSelected: (v) {
                switch (v) {
                  case 'addfav':
                    _showBatchFavDialog();
                    break;
                  case 'refresh':
                    bind.mainLoadFavPeers();
                    bind.mainLoadRecentPeers();
                    _refreshLocalId();
                    break;
                  case 'grid':
                    setState(() => _grid = !_grid);
                    break;
                  case 'asc':
                    setState(() => _asc = !_asc);
                    break;
                }
              },
              itemBuilder: (_) => [
                const PopupMenuItem(
                    value: 'addfav', height: 36, child: Text('批量添加收藏')),
                const PopupMenuItem(
                    value: 'refresh', height: 36, child: Text('刷新')),
                PopupMenuItem(
                    value: 'grid',
                    height: 36,
                    child: Text(_grid ? '网格视图' : '列表视图')),
                PopupMenuItem(
                    value: 'asc',
                    height: 36,
                    child: Text(_asc ? '倒序排列' : '正序排列')),
              ],
            ),
          if (_tab == 2)
            _headToolIcon(Icons.post_add, '批量添加地址簿', _showBatchAbDialog)
          else
            _headToolIcon(Icons.playlist_add_check, '批量', () {
              setState(() {
                _batch = !_batch;
                _batchSel.clear();
              });
            }, active: _batch),
          const SizedBox(width: 4),
          _searchToolButton(),""",
        'toolbar-right')

    apply(
        """        child: Container(
          width: 38,
          height: 44,
          decoration: BoxDecoration(
            border: Border(
              bottom: BorderSide(
                color: active ? _C.blue : Colors.transparent,
                width: 2,
              ),
            ),
          ),
          child: Icon(icon, size: 19, color: active ? _C.text : _C.sub),
        ),""",
        """        child: Container(
          height: 44,
          padding: const EdgeInsets.symmetric(horizontal: 10),
          decoration: BoxDecoration(
            border: Border(
              bottom: BorderSide(
                color: active ? _C.blue : Colors.transparent,
                width: 2,
              ),
            ),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(icon, size: 16, color: active ? _C.blue : _C.sub),
              const SizedBox(width: 6),
              Text(label,
                  style: TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w600,
                      color: active ? _C.blue : _C.sub)),
            ],
          ),
        ),""",
        'tab-icon')

    if 'Widget _headToolIcon(' not in src:
        apply(
            """  Widget _plainToolIcon(IconData icon, String label, VoidCallback onTap,
      {bool active = false}) {
    return Tooltip(
      message: label,
      waitDuration: const Duration(milliseconds: 400),
      child: SizedBox(
        width: 34,
        height: 44,
        child: InkWell(
          onTap: onTap,
          child: Icon(icon, size: 18, color: active ? _C.blue : _C.sub),
        ),
      ),
    );
  }""",
        """  Widget _plainToolIcon(IconData icon, String label, VoidCallback onTap,
      {bool active = false}) {
    return Tooltip(
      message: label,
      waitDuration: const Duration(milliseconds: 400),
      child: SizedBox(
        width: 34,
        height: 44,
        child: InkWell(
          onTap: onTap,
          child: Icon(icon, size: 18, color: active ? _C.blue : _C.sub),
        ),
      ),
    );
  }

  Widget _headToolIcon(IconData icon, String label, VoidCallback onTap,
      {bool active = false}) {
    return Tooltip(
      message: label,
      waitDuration: const Duration(milliseconds: 400),
      child: SizedBox(
        width: 34,
        height: 44,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(6),
          child: Icon(icon, size: 17, color: active ? _C.blue : _C.sub),
        ),
      ),
    );
  }

  Widget _searchToolButton() {
    return Tooltip(
      message: '搜索',
      waitDuration: const Duration(milliseconds: 400),
      child: InkWell(
        onTap: () => setState(() => _showSearch = !_showSearch),
        borderRadius: BorderRadius.circular(8),
        child: Container(
          width: 32,
          height: 30,
          decoration: BoxDecoration(
            color: _showSearch ? _C.blue : _C.blueSoft,
            borderRadius: BorderRadius.circular(8),
          ),
          child: Icon(Icons.search,
              size: 17,
              color: _showSearch ? Colors.white : _C.blue),
        ),
      ),
    );
  }""",
        'head-tool-icons')

    # ---------- 7. 搜索行 ----------
    apply(
        """          const Icon(Icons.search, size: 16, color: Color(0xFFB0B0B0)),
          const SizedBox(width: 8),
          Expanded(
            child: TextField(
              controller: _searchController,
              style: const TextStyle(fontSize: 13, color: _C.text),
              decoration: const InputDecoration(
                isDense: true,
                border: InputBorder.none,
                hintText: '搜索',
                hintStyle: TextStyle(fontSize: 13, color: Color(0xFFB0B0B0)),
              ),""",
        """          const Icon(Icons.search, size: 16, color: _C.muted),
          const SizedBox(width: 8),
          Expanded(
            child: TextField(
              controller: _searchController,
              style: const TextStyle(fontSize: 12.5, color: _C.text),
              decoration: const InputDecoration(
                isDense: true,
                border: InputBorder.none,
                hintText: '搜索设备名称或识别码',
                hintStyle: TextStyle(fontSize: 12.5, color: _C.muted),
              ),""",
        'search-row')

    # ---------- 8. 设备行 ----------
    apply(
        """      child: Container(
        height: 62,
        padding: const EdgeInsets.symmetric(horizontal: 16),
        child: Row(""",
        """      child: Container(
        height: 62,
        color: _C.titleBg,
        padding: const EdgeInsets.symmetric(horizontal: 16),
        child: Row(""",
        'peer-row-bg')

    apply(
        """            _avatar(p, size: 44),
            const SizedBox(width: 14),""",
        """            _avatar(p, size: 40),
            const SizedBox(width: 12),""",
        'peer-row-gap')

    apply(
        """                              fontSize: 14,
                              fontWeight: FontWeight.w500,
                              color: _C.text),""",
        """                              fontSize: 13.5,
                              fontWeight: FontWeight.w600,
                              color: _C.text),""",
        'peer-name-style')

    apply(
        """                    style: const TextStyle(fontSize: 12, color: _C.sub),
                  ),
                ],
              ),
            ),
            _favStar(p, size: 19),""",
        """                    style: const TextStyle(fontSize: 11.5, color: _C.sub),
                  ),
                ],
              ),
            ),
            _favStar(p, size: 18),""",
        'peer-sub-style')

    apply(
        """      separatorBuilder: (_, __) => Divider(
          height: 1,
          thickness: 1,
          color: const Color(0xFFF2F2F2),
          indent: _batch ? 84 : 74),""",
        """      separatorBuilder: (_, __) => Divider(
          height: 1,
          thickness: 1,
          color: _C.line,
          indent: _batch ? 84 : 68),""",
        'list-divider')

    apply(
        """      child: Icon(
        fav ? Icons.star_rounded : Icons.star_border_rounded,
        size: size,
        color: fav ? const Color(0xFFF5A623) : const Color(0xFFBDBDBD),
      ),""",
        """      child: Icon(
        fav ? Icons.star_rounded : Icons.star_border_rounded,
        size: size,
        color: fav ? const Color(0xFFD97706) : _C.muted,
      ),""",
        'fav-star')

    # ---------- 9. 状态栏 ----------
    apply(
        """        return Container(
          height: 34,
          padding: const EdgeInsets.symmetric(horizontal: 16),
          decoration: const BoxDecoration(
            border: Border(top: BorderSide(color: _C.line)),
          ),""",
        """        return Container(
          height: 34,
          padding: const EdgeInsets.symmetric(horizontal: 16),
          decoration: const BoxDecoration(
            color: _C.titleBg,
            border: Border(top: BorderSide(color: _C.line)),
          ),""",
        'statusbar-box')

    apply(
        """                style: const TextStyle(
                    fontSize: 13,
                    height: 1.3,
                    color: _C.sub,
                    fontFamilyFallback: _cnFonts),""",
        """                style: const TextStyle(
                    fontSize: 12,
                    height: 1.3,
                    color: _C.sub,
                    fontFamilyFallback: _cnFonts),""",
        'statusbar-text')

    if src != orig:
        open(path, 'w', encoding='utf-8', newline='\n').write(src)
    print(path, 'applied', len(hits), 'patches:', ','.join(hits))
    return len(hits)


def main():
    arg = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
    if os.path.isfile(arg):
        patch(arg)
        return
    p = os.path.join(arg, 'client_home_page.dart')
    if not os.path.isfile(p):
        raise SystemExit('client_home_page.dart not found under ' + arg)
    patch(p)


if __name__ == '__main__':
    main()
