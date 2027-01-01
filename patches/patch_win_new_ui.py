#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Windows 管理端新 UI 落地补丁（2027-01-01）。

作用范围（只改管理端 UI / 授权入口，不动下发配置与功能参数）：
1. 移除全部官网 / 购买 / 续费 / 去商城入口（激活页、主界面、授权详情、兑换弹窗、增值引导弹窗）；
2. 激活码不限长度（去掉最小 6 位校验，仅非空）；
3. 设置页「固定密码」改为开关 + 开启后自行输入并保存密码；
4. 隐私屏继续作为独立收费附加包（'privacy'），增值引导仅保留「取消 / 已购买，兑换」。

用法: python patch_win_new_ui.py <rdgen/ui 目录>
锚点严格唯一；已改过则幂等跳过；锚点异常直接报错退出。
"""

import os
import sys


def rep(src, old, new, tag):
    n = src.count(old)
    if n == 0:
        return None  # 已应用或不需要改
    if n != 1:
        raise SystemExit('PATCH FAILED %s: anchor matched %d times' % (tag, n))
    return src.replace(old, new, 1)


def patch_license_page(base):
    p = os.path.join(base, 'license_page.dart')
    if not os.path.isfile(p):
        print('skip missing', p)
        return
    src = open(p, encoding='utf-8').read()
    orig = src

    # 视觉主色对齐设计稿 #2B7CF6
    src = rep(src, 'static const blue = Color(0xFF1B72D6);',
              'static const blue = Color(0xFF2B7CF6);', 'lc.color') or src

    # 激活码不限长度
    src = rep(
        src,
        "    if (code.replaceAll(RegExp(r'[^A-Z0-9]'), '').length < 6) {\n"
        "      setState(() => _error = '请填写完整的授权码');\n"
        "      return;\n"
        "    }",
        "    if (code.isEmpty) {\n"
        "      setState(() => _error = '请输入授权码');\n"
        "      return;\n"
        "    }",
        'lc.code-len') or src

    # 移除激活页「去购买」按钮
    src = rep(
        src,
        "          // 2026-11-21：恢复购买授权入口（用户要求恢复所有隐藏按钮）\n"
        "          SizedBox(\n"
        "            height: 34,\n"
        "            child: TextButton(\n"
        "              onPressed: _busy ? null : _buy,\n"
        "              child: const Text('还没有授权码？去购买 →',\n"
        "                  style: TextStyle(fontSize: 12.5, color: _LC.blue)),\n"
        "            ),\n"
        "          ),\n",
        '', 'lc.buy-btn') or src

    # 移除 _buy() 方法
    src = rep(
        src,
        "  Future<void> _buy() async {\n"
        "    await gotoShop(context);\n"
        "  }\n\n",
        '', 'lc.buy-fn') or src

    # 移除授权详情「购买授权」按钮
    src = rep(
        src,
        "        // 2026-11-21：恢复「购买授权」入口（用户要求恢复所有隐藏按钮）\n"
        "        TextButton(\n"
        "          onPressed: () => gotoShop(context),\n"
        "          child: const Text('购买授权',\n"
        "              style: TextStyle(fontSize: 13.5, color: _LC.blue)),\n"
        "        ),\n",
        '', 'lc.detail-buy') or src

    # 移除兑换附加包弹窗「去商城购买」
    src = rep(
        src,
        "            // 没有码的用户也要有出口，点了就能去商城下单\n"
        "            InkWell(\n"
        "              onTap: () => Navigator.of(d).pop('buy'),\n"
        "              child: Padding(\n"
        "                padding: const EdgeInsets.symmetric(vertical: 4),\n"
        "                child: Row(\n"
        "                  mainAxisSize: MainAxisSize.min,\n"
        "                  children: const [\n"
        "                    Text('还没有授权码？',\n"
        "                        style: TextStyle(fontSize: 12.5, color: _LC.sub)),\n"
        "                    Text('去商城购买 →',\n"
        "                        style: TextStyle(\n"
        "                            fontSize: 12.5,\n"
        "                            color: Color(0xFF1B72D6),\n"
        "                            fontWeight: FontWeight.w500)),\n"
        "                  ],\n"
        "                ),\n"
        "              ),\n"
        "            ),\n",
        '', 'lc.redeem-shop') or src
    src = rep(
        src,
        "    if (act == 'buy') {\n"
        "      if (!context.mounted) return;\n"
        "      await gotoShop(context, productId: productId);\n"
        "      return;\n"
        "    }\n",
        '', 'lc.redeem-buy-branch') or src
    src = rep(
        src,
        "content: Text('请先填写附加包授权码；还没有码可点弹窗里的「去商城购买」'),",
        "content: Text('请先填写附加包授权码'),",
        'lc.redeem-hint') or src

    if src != orig:
        open(p, 'w', encoding='utf-8', newline='\n').write(src)
    print('license_page.dart', 'patched' if src != orig else 'unchanged')


def patch_client_home(base):
    p = os.path.join(base, 'client_home_page.dart')
    if not os.path.isfile(p):
        print('skip missing', p)
        return
    src = open(p, encoding='utf-8').read()
    orig = src

    src = rep(src, 'static const blue = Color(0xFF1B72D6);',
              'static const blue = Color(0xFF2B7CF6);', 'ch.color') or src
    src = rep(src, 'static const titleBg = Color(0xFFF7F7F7);',
              'static const titleBg = Color(0xFFFFFFFF);', 'ch.titlebg') or src

    # 移除主界面「官网」按钮
    src = rep(
        src,
        "        // 2026-11-21：恢复官网入口（用户要求恢复所有隐藏按钮）\n"
        "        // 2026-11-25：官网此前误指向购买站，改为品牌官网 kOfficialUrl；\n"
        "        // 购买 / 续费入口仍走 gotoShop(kPurchaseUrl)。\n"
        "        Expanded(flex: 72,\n"
        "            child: _solidButton(\n"
        "                '官网', _C.red, () => openExternalUrl(kOfficialUrl))),\n"
        "        const SizedBox(width: 8),\n",
        '', 'ch.official-btn') or src

    # 移除授权详情「续费」按钮
    src = rep(
        src,
        "        // 2026-12-13：按钮统一为「续费」，链接直达购买站「续费已有授权」栏。\n"
        "        TextButton(\n"
        "          onPressed: () => _upgrade(context),\n"
        "          child: const Text('续费',\n"
        "              style: TextStyle(fontSize: 13.5, color: _C.blue)),\n"
        "        ),\n",
        '', 'ch.renew-btn') or src

    # 移除兑换弹窗「去商城购买」
    src = rep(
        src,
        "            // 没买过的用户也要有明确出口，别只给一个输入框\n"
        "            InkWell(\n"
        "              onTap: () => Navigator.of(ctx).pop('buy'),\n"
        "              child: Padding(\n"
        "                padding: const EdgeInsets.symmetric(vertical: 4),\n"
        "                child: Row(\n"
        "                  mainAxisSize: MainAxisSize.min,\n"
        "                  children: const [\n"
        "                    Text('还没有授权码？',\n"
        "                        style: TextStyle(fontSize: 12.5, color: _C.sub)),\n"
        "                    Text('去商城购买 →',\n"
        "                        style: TextStyle(\n"
        "                            fontSize: 12.5,\n"
        "                            color: Color(0xFF1B72D6),\n"
        "                            fontWeight: FontWeight.w500)),\n"
        "                  ],\n"
        "                ),\n"
        "              ),\n"
        "            ),\n",
        '', 'ch.redeem-shop') or src
    src = rep(
        src,
        "    if (act == 'buy') {\n"
        "      if (!context.mounted) return;\n"
        "      await gotoShop(context, productId: productId);\n"
        "      return;\n"
        "    }\n",
        '', 'ch.redeem-buy-branch') or src
    src = rep(
        src,
        "showToast('请先填写附加包授权码；还没有码可点弹窗里的「去商城购买」');",
        "showToast('请先填写附加包授权码');",
        'ch.redeem-hint') or src

    if src != orig:
        open(p, 'w', encoding='utf-8', newline='\n').write(src)
    print('client_home_page.dart', 'patched' if src != orig else 'unchanged')


def patch_license_client(base):
    p = os.path.join(base, 'license_client.dart')
    if not os.path.isfile(p):
        print('skip missing', p)
        return
    src = open(p, encoding='utf-8').read()
    orig = src

    # 增值引导弹窗移除「购买」外链，仅留「取消 / 已购买，兑换」
    src = rep(
        src,
        "        ElevatedButton(\n"
        "          // 同上：gotoShop 唤起浏览器失败时会弹链接框，必须 await 完成后再关父弹窗。\n"
        "          onPressed: () async {\n"
        "            await gotoShop(context, productId: productId);\n"
        "            onClose();\n"
        "          },\n"
        "          style: ElevatedButton.styleFrom(\n"
        "            backgroundColor: const Color(0xFF1B72D6),\n"
        "            elevation: 0,\n"
        "          ),\n"
        "          child: const Text('购买',\n"
        "              style: TextStyle(fontSize: 13.5, color: Colors.white)),\n"
        "        ),\n",
        '', 'lc.upgrade-buy-btn') or src

    if src != orig:
        open(p, 'w', encoding='utf-8', newline='\n').write(src)
    print('license_client.dart', 'patched' if src != orig else 'unchanged')


def patch_settings(base):
    p = os.path.join(base, 'settings_page.dart')
    if not os.path.isfile(p):
        print('skip missing', p)
        return
    src = open(p, encoding='utf-8').read()
    orig = src

    src = rep(src, 'static const blue = Color(0xFF1B72D6);',
              'static const blue = Color(0xFF2B7CF6);', 'st.color') or src

    if '_fixedPwdOn' not in src:
        src = rep(
            src,
            "  String _quality = 'balanced';\n",
            "  String _quality = 'balanced';\n"
            "  bool _fixedPwdOn = false;\n"
            "  final TextEditingController _fixedPwdCtrl = TextEditingController();\n",
            'st.fields') or src

        src = rep(
            src,
            "    try {\n"
            "      final v = await bind.mainGetUserDefaultOption(key: _kUdpPunch);\n",
            "    try {\n"
            "      final v = await bind.mainGetCommon(key: 'permanent-password-set');\n"
            "      if (mounted) setState(() => _fixedPwdOn = v == 'true');\n"
            "    } catch (_) {}\n"
            "    try {\n"
            "      final v = await bind.mainGetUserDefaultOption(key: _kUdpPunch);\n",
            'st.load') or src

        src = rep(
            src,
            "  static const _kUdpPunch = 'enable-udp-punch';\n",
            "  static const _kUdpPunch = 'enable-udp-punch';\n"
        "\n"
        "  Future<void> _setFixedPwdOn(bool on) async {\n"
        "    setState(() => _fixedPwdOn = on);\n"
        "    if (!on) {\n"
        "      _fixedPwdCtrl.clear();\n"
        "      try {\n"
        "        await bind.mainSetPermanentPasswordWithResult(password: '');\n"
        "      } catch (_) {}\n"
        "    }\n"
        "  }\n"
        "\n"
        "  Future<void> _saveFixedPwd() async {\n"
        "    bool done = false;\n"
        "    try {\n"
        "      done = (await bind.mainSetPermanentPasswordWithResult(\n"
        "              password: _fixedPwdCtrl.text.trim())) =\n"
        "          true;\n"
        "    } catch (_) {}\n"
        "    if (!mounted) return;\n"
        "    ScaffoldMessenger.of(context).showSnackBar(SnackBar(\n"
        "      content: Text(done ? '固定密码已更新' : '保存失败，请重试'),\n"
        "      duration: const Duration(seconds: 2),\n"
        "    ));\n"
        "  }\n",
        'st.fixed-fns') or src

    src = rep(
        src,
        "      _card('固定密码', [\n"
        "        const Text(\n"
        "          '设置后，对方连接本机时必须输入这个密码。留空保存即清除。',\n"
        "          style: TextStyle(fontSize: 12.5, height: 1.65, color: _SC.sub),\n"
        "        ),\n"
        "        const SizedBox(height: 14),\n"
        "        _primaryBtn('设置固定密码', _setPassword),\n"
        "      ]),\n",
        "      _card('固定密码', [\n"
        "        _row(\n"
        "            '启用固定密码',\n"
        "            Switch(value: _fixedPwdOn, onChanged: _setFixedPwdOn)),\n"
        "        if (_fixedPwdOn) ...[\n"
        "          const SizedBox(height: 6),\n"
        "          TextField(\n"
        "            controller: _fixedPwdCtrl,\n"
        "            obscureText: true,\n"
        "            style: const TextStyle(fontSize: 13),\n"
        "            decoration: const InputDecoration(\n"
        "              isDense: true,\n"
        "              hintText: '输入自定义固定密码（留空保存 = 清除）',\n"
        "              border: OutlineInputBorder(),\n"
        "            ),\n"
        "          ),\n"
        "          const SizedBox(height: 10),\n"
        "          _primaryBtn('保存固定密码', _saveFixedPwd),\n"
        "        ],\n"
        "        const SizedBox(height: 10),\n"
        "        const Text(\n"
        "          '开启后可自行设置密码；设置后，对方连接本机时必须输入这个密码。'\n"
        "          '留空保存即清除。',\n"
        "          style: TextStyle(fontSize: 12.5, height: 1.65, color: _SC.sub),\n"
        "        ),\n"
        "      ]),\n",
        'st.security') or src

    if src != orig:
        open(p, 'w', encoding='utf-8', newline='\n').write(src)
    print('settings_page.dart', 'patched' if src != orig else 'unchanged')


def patch_all_shop_links(base):
    """全面清除购买/商城/官网链接按钮；收费门禁与档位限制保持不变。"""
    # 1) license_client.dart：统一兑换弹窗
    p = os.path.join(base, 'license_client.dart')
    if not os.path.isfile(p):
        print('skip missing', p)
        return
    src = open(p, encoding='utf-8').read()
    orig = src
    src = rep(
        src,
        "          InkWell(\n"
        "            onTap: () => Navigator.of(ctx).pop('buy'),\n"
        "            child: const Padding(\n"
        "              padding: EdgeInsets.symmetric(vertical: 4),\n"
        "              child: Text('还没有授权码？去商城购买 →',\n"
        "                  style: TextStyle(\n"
        "                      fontSize: 12.5,\n"
        "                      color: Color(0xFF1B72D6),\n"
        "                      fontWeight: FontWeight.w500)),\n"
        "            ),\n"
        "          ),\n",
        '', 'lc.redeem-shop2') or src
    src = rep(
        src,
        "  if (act == 'buy') {\n"
        "    await gotoShop(context, productId: productId);\n"
        "    return false;\n"
        "  }\n",
        '', 'lc.redeem-buy2') or src
    src = rep(
        src,
        "showToast('请先填写附加包授权码；还没有码可点弹窗里的「去商城购买」');",
        "showToast('请先填写附加包授权码');",
        'lc.redeem-hint2') or src
    if src != orig:
        open(p, 'w', encoding='utf-8', newline='\n').write(src)
    print('license_client.dart shop-links', 'patched' if src != orig else 'unchanged')

    # 2) screen_wall_page.dart：屏幕墙档位/群控兑换弹窗（收费模式不变，仅去购买链接）
    p = os.path.join(base, 'screen_wall_page.dart')
    if not os.path.isfile(p):
        print('skip missing', p)
        return
    src = open(p, encoding='utf-8').read()
    orig = src
    src = rep(
        src,
        "            // 没买过的用户也要有明确出口，别只给一个输入框\n"
        "            InkWell(\n"
        "              onTap: () => Navigator.of(ctx).pop('buy'),\n"
        "              child: Padding(\n"
        "                padding: const EdgeInsets.symmetric(vertical: 4),\n"
        "                child: Row(\n"
        "                  mainAxisSize: MainAxisSize.min,\n"
        "                  children: [\n"
        "                    Text('还没有授权码？',\n"
        "                        style: TextStyle(fontSize: 12.5, color: _C.sub)),\n"
        "                    Text('去商城购买 →',\n"
        "                        style: TextStyle(\n"
        "                            fontSize: 12.5,\n"
        "                            color: Color(0xFF1B72D6),\n"
        "                            fontWeight: FontWeight.w500)),\n"
        "                  ],\n"
        "                ),\n"
        "              ),\n"
        "            ),\n",
        '', 'sw.redeem-shop') or src
    src = rep(
        src,
        "    if (act == 'buy') {\n"
        "      if (!mounted) return;\n"
        "      await gotoShop(context, productId: productId);\n"
        "      return;\n"
        "    }\n",
        '', 'sw.redeem-buy') or src
    src = rep(
        src,
        "content: Text('请先填写附加包授权码；还没有码可点弹窗里的「去商城购买」'),",
        "content: Text('请先填写附加包授权码'),",
        'sw.redeem-hint') or src
    if src != orig:
        open(p, 'w', encoding='utf-8', newline='\n').write(src)
    print('screen_wall_page.dart shop-links', 'patched' if src != orig else 'unchanged')

    # 3) settings_page.dart：关于页「官方网站」入口
    p = os.path.join(base, 'settings_page.dart')
    if not os.path.isfile(p):
        print('skip missing', p)
        return
    src = open(p, encoding='utf-8').read()
    orig = src
    src = rep(
        src,
        "        // 2026-11-21：恢复官方网站入口（用户要求恢复所有隐藏项）\n"
        "        // 2026-11-25：官网此前误指向购买站 1t.8kub.cn，改为品牌官网 kOfficialUrl。\n"
        "        _row(\n"
        "            '官方网站',\n"
        "            InkWell(\n"
        "              onTap: () => openExternalUrl(kOfficialUrl),\n"
        "              child: const Text(kOfficialUrl,\n"
        "                  style: TextStyle(fontSize: 12.5, color: _SC.blue)),\n"
        "            )),\n",
        '', 'st.official') or src
    if src != orig:
        open(p, 'w', encoding='utf-8', newline='\n').write(src)
    print('settings_page.dart shop-links', 'patched' if src != orig else 'unchanged')

    # 4) license_page.dart / client_home_page.dart：遗留未调用的购买方法
    p = os.path.join(base, 'license_page.dart')
    if not os.path.isfile(p):
        print('skip missing', p)
        return
    src = open(p, encoding='utf-8').read()
    if 'Future<void> buy() async {' in src:
        src = rep(src,
                  "  Future<void> buy() async {\n"
                  "    await gotoShop(context);\n"
                  "  }\n\n",
                  '', 'lc.legacy-buy') or src
        open(p, 'w', encoding='utf-8', newline='\n').write(src)
        print('license_page.dart legacy buy removed')

    p = os.path.join(base, 'client_home_page.dart')
    if not os.path.isfile(p):
        print('skip missing', p)
        return
    src = open(p, encoding='utf-8').read()
    if 'Future<void> _upgrade(BuildContext context) async {' in src:
        start = src.find('  Future<void> _upgrade(BuildContext context) async {')
        end = src.find('\n  /// 兑换附加包：', start)
        if start < 0 or end < 0:
            raise SystemExit('PATCH FAILED ch.legacy-upgrade: anchor not found')
        src = src[:start] + src[end + 1:]
        open(p, 'w', encoding='utf-8', newline='\n').write(src)
        print('client_home_page.dart legacy upgrade removed')


def main():
    arg = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
    dirs = []
    if os.path.isfile(os.path.join(arg, 'license_page.dart')):
        dirs = [arg]
    else:
        for cand in (os.path.join(arg, 'flutter', 'lib', 'desktop', 'pages'),
                     os.path.join(arg, 'ui')):
            if os.path.isfile(os.path.join(cand, 'license_page.dart')):
                dirs.append(cand)
        if not dirs:
            raise SystemExit('UI dir not found under ' + arg)
    for d in dirs:
        print('=== patch UI dir:', d)
        patch_license_page(d)
        patch_client_home(d)
        patch_license_client(d)
        patch_settings(d)
        patch_all_shop_links(d)
    print('WIN_NEW_UI_OK')


if __name__ == '__main__':
    main()
