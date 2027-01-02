"""Windows 管理端 UI 修复（第三轮）：
1. 标题栏「主题」假按钮 -> 真正可切换 5 套皮肤的菜单入口
2. 标题栏补最小化按钮
3. 设备列表工具条补可见的「排列」「列表/宫格」切换按钮
4. dispose 补 hySkinNotifier.removeListener，避免旧页面泄漏
5. 主界面若干硬编码浅色文字改为动态皮肤色（深色皮肤可读）
幂等，可重复执行。
"""
import os
import sys


def apply(src, old, new, tag):
    if new.strip() in src:
        return src, 0
    if old not in src:
        raise SystemExit('ANCHOR_MISSING: ' + tag)
    if src.count(old) != 1:
        raise SystemExit('ANCHOR_AMBIGUOUS: ' + tag)
    print('  applied', tag)
    return src.replace(old, new, 1), 1


def patch(path):
    orig = open(path, encoding='utf-8').read()
    src = orig

    # 1. 标题栏皮肤菜单（替换 showToast 假按钮）
    old_theme = """            _winButton(Icons.nightlight_round,
                () => showToast('当前为浅色主题'),
                size: 15, tooltip: '主题'),"""
    new_theme = """            PopupMenuButton<int>(
              tooltip: '界面皮肤',
              padding: EdgeInsets.zero,
              icon: Icon(Icons.palette_outlined, size: 15, color: _C.sub),
              onSelected: (v) => hySetSkin(v),
              itemBuilder: (_) => [
                for (var i = 0; i < hySkins.length; i++)
                  PopupMenuItem<int>(
                    value: i,
                    height: 34,
                    child: Row(
                      children: [
                        Icon(
                            i == hySkinNotifier.value
                                ? Icons.check
                                : Icons.radio_button_unchecked,
                            size: 14,
                            color: _C.blue),
                        const SizedBox(width: 8),
                        Text(hySkins[i].name,
                            style: TextStyle(fontSize: 12, color: _C.text)),
                      ],
                    ),
                  ),
              ],
            ),"""
    src, n1 = apply(src, old_theme, new_theme, 'title.skinMenu')

    # 2. 标题栏最小化按钮
    old_max = """            _winButton(Icons.crop_square, _toggleMaximize,
                size: 13, tooltip: '最大化 / 还原'),"""
    new_max = """            _winButton(Icons.remove, _minimizeWindow,
                size: 15, tooltip: '最小化'),
            _winButton(Icons.crop_square, _toggleMaximize,
                size: 13, tooltip: '最大化 / 还原'),"""
    src, n2 = apply(src, old_max, new_max, 'title.minimizeBtn')

    # 2b. 最小化实现
    old_fs = """  Future<void> _toggleFullScreen() async {"""
    new_fs = """  Future<void> _minimizeWindow() async {
    try {
      await windowManager.minimize();
    } catch (_) {}
  }

  Future<void> _toggleFullScreen() async {"""
    src, n3 = apply(src, old_fs, new_fs, 'title.minimizeImpl')

    # 3. 工具条可见的排列 + 宫格切换按钮
    old_spacer = """          _plainToolIcon(Icons.settings_outlined, '设置', _openSettings),
          const Spacer(),"""
    new_spacer = """          _plainToolIcon(Icons.settings_outlined, '设置', _openSettings),
          const Spacer(),
          if (_tab != 2) ...[
            _headToolIcon(Icons.swap_vert,
                _asc ? '正序排列（点击倒序）' : '倒序排列（点击正序）',
                () => setState(() => _asc = !_asc)),
            _headToolIcon(
                _grid ? Icons.view_list : Icons.grid_view_rounded,
                _grid ? '宫格视图（点击切列表）' : '列表视图（点击切宫格）',
                () => setState(() => _grid = !_grid),
                active: _grid),
            const SizedBox(width: 4),
          ],"""
    src, n4 = apply(src, old_spacer, new_spacer, 'toolbar.sortAndGrid')

    # 3b. 状态条「启动服务」按钮常驻（原先仅 offline 时出现）
    old_svc = """              if (offline)
                TextButton(
                  onPressed: _startService,
                  style: TextButton.styleFrom(
                    padding: const EdgeInsets.symmetric(horizontal: 10),
                    minimumSize: const Size(0, 24),
                    tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                  ),
                  child: Text(
                    '启动服务',
                    style: TextStyle(
                        fontSize: 12,
                        color: _C.blue,
                        fontFamilyFallback: _cnFonts),
                  ),
                ),"""
    new_svc = """              // 2027-01-02：常驻「启动服务」按钮，在线/离线均可手动重启被控服务
              TextButton(
                onPressed: _startService,
                style: TextButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 10),
                  minimumSize: const Size(0, 24),
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.play_arrow_outlined, size: 13, color: _C.blue),
                    const SizedBox(width: 3),
                    Text(
                      '启动服务',
                      style: TextStyle(
                          fontSize: 12,
                          color: _C.blue,
                          fontFamilyFallback: _cnFonts),
                    ),
                  ],
                ),
              ),"""
    src, n3b = apply(src, old_svc, new_svc, 'statusbar.startServiceAlways')

    # 4. dispose 移除皮肤监听
    old_dispose = """    windowManager.removeListener(this);"""
    new_dispose = """    windowManager.removeListener(this);
    hySkinNotifier.removeListener(_onHySkinChanged);"""
    src, n5 = apply(src, old_dispose, new_dispose, 'lifecycle.removeSkinListener')

    # 5. 硬编码浅色 -> 动态皮肤色（保持深色科技风可读）
    color_fixes = [
        ('style: const TextStyle(fontSize: 13, color: Color(0xFF666666))',
         'style: TextStyle(fontSize: 13, color: _C.sub)'),
        ('style: const TextStyle(fontSize: 12.5, color: Color(0xFF666666))',
         'style: TextStyle(fontSize: 12.5, color: _C.sub)'),
        ('color: const Color(0xFFEDF4FC)', 'color: _C.blueSoft'),
        ('fillColor: const Color(0xFFF8FAFD)', 'fillColor: _C.inputBg'),
    ]
    n6 = 0
    for a, b in color_fixes:
        c = src.count(a)
        if c:
            src = src.replace(a, b)
            n6 += c
            print('  colorfix', c, a[:44])

    if src != orig:
        open(path, 'w', encoding='utf-8', newline='\n').write(src)
    print(path, 'applied', n1 + n2 + n3 + n3b + n4 + n5, 'anchors,', n6, 'colors')


def main():
    arg = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
    dirs = []
    if os.path.isfile(os.path.join(arg, 'client_home_page.dart')):
        dirs = [arg]
    else:
        for cand in (os.path.join(arg, 'flutter', 'lib', 'desktop', 'pages'),
                     os.path.join(arg, 'ui')):
            if os.path.isfile(os.path.join(cand, 'client_home_page.dart')):
                dirs.append(cand)
        if not dirs:
            raise SystemExit('UI dir not found under ' + arg)
    for d in dirs:
        print('=== patch fix3 UI dir:', d)
        patch(os.path.join(d, 'client_home_page.dart'))
    print('WIN_UI_FIX3_OK')


if __name__ == '__main__':
    main()
