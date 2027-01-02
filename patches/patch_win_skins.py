#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Windows 管理端 5 套界面皮肤（一套安装包内切换，即时生效并持久化）。

皮肤定义放 license_client.dart（主界面/激活页/设置页共同依赖）；
三个页面通过 hySkinNotifier 监听切换并 setState 重建。
严格唯一锚点、幂等、不改任何门禁 / 下发配置 / 功能回调。

用法: python patch_win_skins.py <rdgen/ui 目录>
"""

import os
import sys

SKIN_CORE = r'''

// ============================================================
// HyDesk 界面皮肤（5 套，一套安装包内切换，设置页即时生效）
// 0 商务蓝 / 1 深色科技风 / 2 极简纯白 / 3 青绿商务 / 4 暖灰护眼
// ============================================================
class HySkinPalette {
  final String name;
  final Color appBg;
  final Color surface;
  final Color subtle;
  final Color hover;
  final Color inputBg;
  final Color border;
  final Color borderStrong;
  final Color text;
  final Color sub;
  final Color muted;
  final Color brand;
  final Color brandSoft;
  final Color green;
  final Color greenSoft;
  final Color teal;
  final Color dark;
  final Color warnBg;
  final Color warnText;
  final Color warnIcon;
  final Color idCardBg;
  final bool isDark;

  const HySkinPalette({
    required this.name,
    required this.appBg,
    required this.surface,
    required this.subtle,
    required this.hover,
    required this.inputBg,
    required this.border,
    required this.borderStrong,
    required this.text,
    required this.sub,
    required this.muted,
    required this.brand,
    required this.brandSoft,
    required this.green,
    required this.greenSoft,
    required this.teal,
    required this.dark,
    required this.warnBg,
    required this.warnText,
    required this.warnIcon,
    required this.idCardBg,
    required this.isDark,
  });
}

const hySkins = <HySkinPalette>[
  HySkinPalette(
    name: '商务蓝',
    appBg: Color(0xFFF4F6FA),
    surface: Color(0xFFFFFFFF),
    subtle: Color(0xFFF0F3F8),
    hover: Color(0xFFEAF1FD),
    inputBg: Color(0xFFF7F9FC),
    border: Color(0xFFE4E9F1),
    borderStrong: Color(0xFFD3DBE8),
    text: Color(0xFF1B2433),
    sub: Color(0xFF5B6980),
    muted: Color(0xFF93A0B4),
    brand: Color(0xFF2B7CF6),
    brandSoft: Color(0xFFE8F1FF),
    green: Color(0xFF16A34A),
    greenSoft: Color(0xFFE6F8ED),
    teal: Color(0xFF0D9488),
    dark: Color(0xFF1B2433),
    warnBg: Color(0xFFFFF5E5),
    warnText: Color(0xFFD97706),
    warnIcon: Color(0xFFD97706),
    idCardBg: Color(0xFFE8F1FF),
    isDark: false,
  ),
  HySkinPalette(
    name: '深色科技风',
    appBg: Color(0xFF12161F),
    surface: Color(0xFF1A202C),
    subtle: Color(0xFF222A38),
    hover: Color(0xFF253447),
    inputBg: Color(0xFF151A24),
    border: Color(0xFF2B3444),
    borderStrong: Color(0xFF3A4659),
    text: Color(0xFFEEF2F8),
    sub: Color(0xFFA3B0C4),
    muted: Color(0xFF6D7B91),
    brand: Color(0xFF4B94FF),
    brandSoft: Color(0xFF1C2E4A),
    green: Color(0xFF34D399),
    greenSoft: Color(0xFF14332C),
    teal: Color(0xFF14B8A6),
    dark: Color(0xFF334155),
    warnBg: Color(0xFF3A2B16),
    warnText: Color(0xFFFBBF24),
    warnIcon: Color(0xFFFBBF24),
    idCardBg: Color(0xFF1C2E4A),
    isDark: true,
  ),
  HySkinPalette(
    name: '极简纯白',
    appBg: Color(0xFFFFFFFF),
    surface: Color(0xFFFFFFFF),
    subtle: Color(0xFFF5F5F5),
    hover: Color(0xFFF0F0F0),
    inputBg: Color(0xFFFAFAFA),
    border: Color(0xFFE8E8E8),
    borderStrong: Color(0xFFD0D0D0),
    text: Color(0xFF111111),
    sub: Color(0xFF666666),
    muted: Color(0xFFA0A0A0),
    brand: Color(0xFF1F2937),
    brandSoft: Color(0xFFF0F1F3),
    green: Color(0xFF15803D),
    greenSoft: Color(0xFFECFDF3),
    teal: Color(0xFF0F766E),
    dark: Color(0xFF111111),
    warnBg: Color(0xFFFFFBEB),
    warnText: Color(0xFFB45309),
    warnIcon: Color(0xFFB45309),
    idCardBg: Color(0xFFF7F8FA),
    isDark: false,
  ),
  HySkinPalette(
    name: '青绿商务',
    appBg: Color(0xFFEEF6F4),
    surface: Color(0xFFFFFFFF),
    subtle: Color(0xFFE3F0EC),
    hover: Color(0xFFD8ECE6),
    inputBg: Color(0xFFF4FAF8),
    border: Color(0xFFD7E8E3),
    borderStrong: Color(0xFFBFD9D2),
    text: Color(0xFF152C29),
    sub: Color(0xFF4D6A65),
    muted: Color(0xFF89A39E),
    brand: Color(0xFF0D9488),
    brandSoft: Color(0xFFDFF3EF),
    green: Color(0xFF16A34A),
    greenSoft: Color(0xFFE6F8ED),
    teal: Color(0xFF0F766E),
    dark: Color(0xFF152C29),
    warnBg: Color(0xFFFFF5E5),
    warnText: Color(0xFFD97706),
    warnIcon: Color(0xFFD97706),
    idCardBg: Color(0xFFDFF3EF),
    isDark: false,
  ),
  HySkinPalette(
    name: '暖灰护眼',
    appBg: Color(0xFFF2EFE9),
    surface: Color(0xFFFAF8F4),
    subtle: Color(0xFFEAE5DC),
    hover: Color(0xFFE6E0D4),
    inputBg: Color(0xFFF5F1EA),
    border: Color(0xFFDDD6CA),
    borderStrong: Color(0xFFC9BFAF),
    text: Color(0xFF2E2A24),
    sub: Color(0xFF6B6358),
    muted: Color(0xFF9A9184),
    brand: Color(0xFF2E5EA8),
    brandSoft: Color(0xFFE4EAF4),
    green: Color(0xFF2E7D52),
    greenSoft: Color(0xFFE3EFE7),
    teal: Color(0xFF2A7E79),
    dark: Color(0xFF2E2A24),
    warnBg: Color(0xFFFBF0DD),
    warnText: Color(0xFFB87824),
    warnIcon: Color(0xFFB87824),
    idCardBg: Color(0xFFE8EDF5),
    isDark: false,
  ),
];

final ValueNotifier<int> hySkinNotifier = ValueNotifier<int>(0);

HySkinPalette get hySkin =>
    hySkins[hySkinNotifier.value.clamp(0, hySkins.length - 1)];

Future<void> hyLoadSkin() async {
  try {
    final v = await bind.mainGetUserDefaultOption(key: 'hy-skin');
    final i = int.tryParse(v ?? '') ?? 0;
    hySkinNotifier.value = i.clamp(0, hySkins.length - 1);
  } catch (_) {}
}

Future<void> hySetSkin(int index) async {
  final i = index.clamp(0, hySkins.length - 1);
  hySkinNotifier.value = i;
  try {
    await bind.mainSetUserDefaultOption(key: 'hy-skin', value: '$i');
  } catch (_) {}
}
'''


def rep(src, old, new, tag):
    n = src.count(old)
    if n == 0:
        return None
    if n != 1:
        raise SystemExit('SKINS FAILED %s: anchor matched %d times' % (tag, n))
    return src.replace(old, new, 1)


def strip_const(src, prefixes):
    """移除 const 上下文中引用动态主题 token 的 const 关键字。"""
    out = []
    i = 0
    n = len(src)
    removed = 0
    while i < n:
        if (src.startswith('const', i)
                and (i == 0 or not (src[i - 1].isalnum() or src[i - 1] == '_'))
                and (i + 5 == n or not (src[i + 5].isalnum() or src[i + 5] == '_'))):
            j = i + 5
            while j < n and src[j] in ' \t':
                j += 1
            k = j
            depth = 0
            end = -1
            while k < n:
                c = src[k]
                if c in ("'", '"'):
                    q = c
                    k += 1
                    while k < n:
                        if src[k] == '\\':
                            k += 2
                            continue
                        if src[k] == q:
                            k += 1
                            break
                        k += 1
                    continue
                if c == '/':
                    if k + 1 < n and src[k + 1] == '/':
                        nl = src.find('\n', k)
                        k = n if nl < 0 else nl
                        continue
                    if k + 1 < n and src[k + 1] == '*':
                        en = src.find('*/', k + 2)
                        k = n if en < 0 else en + 2
                        continue
                if c in '([{':
                    depth += 1
                elif c in ')]}':
                    depth -= 1
                    if depth == 0 and c == ')':
                        end = k + 1
                        break
                elif depth == 0 and c in ',;':
                    end = k
                    break
                k += 1
            seg = src[j:end if end >= 0 else min(n, j + 200)]
            if any(p in seg for p in prefixes):
                removed += 1
                i = j
                continue
        out.append(src[i])
        i += 1
    return ''.join(out), removed


def patch(path, kind):
    src = open(path, encoding='utf-8').read()
    orig = src
    hits = []

    def apply(old, new, tag):
        nonlocal src
        r = rep(src, old, new, tag)
        if r is not None:
            src = r
            hits.append(tag)

    if kind == 'core':
        if 'class HySkinPalette' not in src:
            src = src.rstrip() + '\n' + SKIN_CORE
            hits.append('core')
    elif kind == 'home':
        apply(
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
            """class _C {
  static Color get blue => hySkin.brand;
  static Color get blueSoft => hySkin.brandSoft;
  static Color get inputBg => hySkin.inputBg;
  static Color get borderStrong => hySkin.borderStrong;
  static Color get red => const Color(0xFFE5484D);
  static Color get teal => hySkin.teal;
  static Color get green => hySkin.green;
  static Color get greenSoft => hySkin.greenSoft;
  static Color get dark => hySkin.dark;
  static Color get text => hySkin.text;
  static Color get sub => hySkin.sub;
  static Color get muted => hySkin.muted;
  static Color get line => hySkin.border;
  static Color get appBg => hySkin.appBg;
  static Color get surface => hySkin.surface;
  static Color get subtle => hySkin.subtle;
  static Color get hover => hySkin.hover;
  static Color get idCardBg => hySkin.idCardBg;
  static Color get warnBg => hySkin.warnBg;
  static Color get warnText => hySkin.warnText;
  static Color get warnIcon => hySkin.warnIcon;
  static Color get titleBg => hySkin.surface;
}""",
            'home.tokens')

        apply('color: _C.blueSoft,\n            border: Border.all(color: _C.line),',
              'color: _C.idCardBg,\n            border: Border.all(color: _C.line),',
              'home.idcard')

        apply(
            """        color: Colors.white,
        child: Stack(""",
            """        color: _C.surface,
        child: Stack(""",
            'home.rootbg')

        apply('                      color: Colors.white,\n'
              '                      borderRadius: BorderRadius.circular(6),\n'
              '                      border: Border.all(color: _C.line),',
              '                      color: _C.surface,\n'
              '                      borderRadius: BorderRadius.circular(6),\n'
              '                      border: Border.all(color: _C.line),',
              'home.chipbg')

        apply('      color: Colors.white,\n      position: PopupMenuPosition.under,',
              '      color: _C.surface,\n      position: PopupMenuPosition.under,',
              'home.popupbg')

        apply(
            """  void initState() {
    super.initState();
    bind.mainLoadFavPeers();""",
            """  void _onHySkinChanged() {
    if (mounted) setState(() {});
  }

  @override
  void initState() {
    super.initState();
    hyLoadSkin().then((_) => _onHySkinChanged());
    hySkinNotifier.addListener(_onHySkinChanged);
    bind.mainLoadFavPeers();""",
            'home.init')

        apply(
            """  void dispose() {
    _peers.dispose();""",
            """  void dispose() {
    hySkinNotifier.removeListener(_onHySkinChanged);
    _peers.dispose();""",
            'home.dispose')

        src, n = strip_const(src, ('_C.',))
        hits.append('home.const(%d)' % n)
        print(path, 'applied', ','.join(hits))
    elif kind == 'license':
        apply(
            """class _LC {
  static const blue = Color(0xFF2B7CF6);
  static const text = Color(0xFF1F2937);
  static const sub = Color(0xFF6B7280);
  static const line = Color(0xFFE3E8F0);
  static const red = Color(0xFFE23B3B);
}""",
            """class _LC {
  static Color get blue => hySkin.brand;
  static Color get text => hySkin.text;
  static Color get sub => hySkin.sub;
  static Color get line => hySkin.border;
  static Color get red => const Color(0xFFE5484D);
  static Color get surface => hySkin.surface;
  static Color get appBg => hySkin.appBg;
  static Color get inputBg => hySkin.inputBg;
  static Color get borderStrong => hySkin.borderStrong;
}""",
            'license.tokens')

        apply('      backgroundColor: const Color(0xFFF5F7FB),',
              '      backgroundColor: _LC.appBg,',
              'license.scaffoldbg')

        apply('  Widget kv(String k, String v, {Color color = _LC.text, bool bold = false}) {',
              '  Widget kv(String k, String v, {Color? color, bool bold = false}) {',
              'license.kv-default')

        apply('                    color: color,\n'
              '                    fontWeight: bold ? FontWeight.w600 : FontWeight.w400)),',
              '                    color: color ?? _LC.text,\n'
              '                    fontWeight: bold ? FontWeight.w600 : FontWeight.w400)),',
              'license.kv-use')

        apply(
            """  void initState() {
    super.initState();
    _check();""",
            """  void _onHySkinChanged() {
    if (mounted) setState(() {});
  }

  @override
  void initState() {
    super.initState();
    hyLoadSkin().then((_) => _onHySkinChanged());
    hySkinNotifier.addListener(_onHySkinChanged);
    _check();""",
            'license.gate.init')

        apply(
            """  void dispose() {
    _timer?.cancel();
    LicenseClient.instance.revoked.removeListener(_check);""",
            """  void dispose() {
    hySkinNotifier.removeListener(_onHySkinChanged);
    _timer?.cancel();
    LicenseClient.instance.revoked.removeListener(_check);""",
            'license.gate.dispose')

        apply(
            """  void initState() {
    super.initState();
    if (widget.blocked) _error = widget.blockMessage;""",
            """  void _onHySkinChanged() {
    if (mounted) setState(() {});
  }

  @override
  void initState() {
    super.initState();
    hySkinNotifier.addListener(_onHySkinChanged);
    if (widget.blocked) _error = widget.blockMessage;""",
            'license.activate.init')

        apply(
            """  void dispose() {
    _controller.dispose();
    _focus.dispose();""",
            """  void dispose() {
    hySkinNotifier.removeListener(_onHySkinChanged);
    _controller.dispose();
    _focus.dispose();""",
            'license.activate.dispose')

        src, n = strip_const(src, ('_LC.',))
        hits.append('license.const(%d)' % n)
        print(path, 'applied', ','.join(hits))
    elif kind == 'settings':
        apply(
            """class _SC {
  static const blue = Color(0xFF2B7CF6);
  static const text = Color(0xFF333333);
  static const sub = Color(0xFF7A7A7A);
  static const line = Color(0xFFE7E7E7);
  static const titleBg = Color(0xFFF7F7F7);
}""",
            """class _SC {
  static Color get blue => hySkin.brand;
  static Color get text => hySkin.text;
  static Color get sub => hySkin.sub;
  static Color get line => hySkin.border;
  static Color get titleBg => hySkin.subtle;
  static Color get surface => hySkin.surface;
}""",
            'settings.tokens')

        apply("        color: Colors.white,\n        borderRadius: BorderRadius.circular(8),",
              "        color: _SC.surface,\n        borderRadius: BorderRadius.circular(8),",
              'settings.cardbg')

        if 'Widget _skinPicker()' not in src:
            apply(
                """      _card('外观', [
        _row('语言', _langPicker()),
        const SizedBox(height: 4),
        _row('主题', _themePicker()),
      ]),""",
                """      _card('外观', [
        _row('语言', _langPicker()),
        const SizedBox(height: 4),
        _row('主题', _themePicker()),
        const SizedBox(height: 4),
        _row('界面皮肤', _skinPicker()),
      ]),""",
                'settings.skinrow')

            apply(
                """  // ---------------- 组件 ----------------""",
                """  Widget _skinPicker() {
    final idx = hySkinNotifier.value;
    return Wrap(
      spacing: 6,
      runSpacing: 6,
      children: [
        for (var i = 0; i < hySkins.length; i++)
          ChoiceChip(
            label: Text(hySkins[i].name,
                style: TextStyle(
                    fontSize: 11.5,
                    color: i == idx ? Colors.white : _SC.text)),
            selected: i == idx,
            selectedColor: _SC.blue,
            backgroundColor: _SC.surface,
            onSelected: (_) => hySetSkin(i),
          ),
      ],
    );
  }

  // ---------------- 组件 ----------------""",
                'settings.skinpicker')

        if 'void _onHySkinChanged()' not in src:
            apply(
                """  @override
  Widget build(BuildContext context) {""",
                """  void _onHySkinChanged() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    hySkinNotifier.removeListener(_onHySkinChanged);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {""",
                'settings.lifecycle')

            apply(
                """  void initState() {
    super.initState();""",
                """  void initState() {
    super.initState();
    hyLoadSkin().then((_) => _onHySkinChanged());
    hySkinNotifier.addListener(_onHySkinChanged);""",
                'settings.init')

        src, n = strip_const(src, ('_SC.',))
        hits.append('settings.const(%d)' % n)
        print(path, 'applied', ','.join(hits))

    if src != orig:
        open(path, 'w', encoding='utf-8', newline='\n').write(src)


def main():
    arg = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
    dirs = []
    if os.path.isfile(os.path.join(arg, 'license_client.dart')):
        dirs = [arg]
    else:
        for cand in (os.path.join(arg, 'flutter', 'lib', 'desktop', 'pages'),
                     os.path.join(arg, 'ui')):
            if os.path.isfile(os.path.join(cand, 'license_client.dart')):
                dirs.append(cand)
        if not dirs:
            raise SystemExit('UI dir not found under ' + arg)
    for d in dirs:
        print('=== patch skins UI dir:', d)
        for fn, kind in [('license_client.dart', 'core'),
                         ('client_home_page.dart', 'home'),
                         ('license_page.dart', 'license'),
                         ('settings_page.dart', 'settings')]:
            patch(os.path.join(d, fn), kind)
    print('WIN_SKINS_OK')


if __name__ == '__main__':
    main()
