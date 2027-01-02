# -*- coding: utf-8 -*-
"""【HyDesk】2027-01-02：全端切换至 sq.hydesk.cn 授权中心（v2 API）。

- 客户端激活 / 心跳 / 解绑改走 https://sq.hydesk.cn/api/v2/client/*；
- 按产品组 API Key 逐组尝试识别激活码所属版本（标准版 / 专业版 / 分区版）；
- 新授权中心不返回 config，按产品组与激活码映射现有三套配置下发；
- 激活页与授权详情加入在线支付 / 续费入口。
幂等：所有替换均为唯一锚点，重复执行 0 命中。
"""
import os
import sys
import json

SQ_GROUP_KEYS = json.loads(r'''{
  "std": "6c68e98a3ce0e6b213b98016c4bc26e5c387a5482baa2037fd851b74bc8949c1",
  "pro": "e3e0eceaa63b9133832f24edd15a6d646fa9fa2c97a64737ad759733788ac3d8",
  "zone": "51dadb3c8433cb58b9ee500883e7106cc1dcd449a4f3f225cb438ff4e9fbe8d8",
  "zone_sh": "c12a2e73b268a575ae30570539af45fc6d8d997486650556266488a56e34dae1",
  "zone_bj": "a574b2277bf8ae7285eaf28ab833ea4481c06667b1c61f4b71cd830cd53de5fa",
  "zone_xa": "17365090174a9e078a624deb63369db1db9b004462a20196332baee8381f48e1"
}''')

SQ_CONST_BLOCK = r'''/// 授权中心产品组 API Key：激活时逐组尝试，按返回组名决定配置下发。
const kSqGroupKeys = <String, String>{
%%SQ_KEYS%%
};

/// 现有配置映射（沿用原授权站 std / pro / a-z 分区配置）。
const kSqCommonKey = 'R9fd+JtTBGFyiTAeSjCmssTeusmcHX3tlDjTULT83fE=';
const kSqZoneAb = <String, String>{
  'a': 'https://hd.fcpx0.cn/ab',
  'b': 'https://hd.fcpx0.cn/ab',
  'c': 'https://hd.fcpx0.cn/ab',
  'd': 'https://hd.fcpx0.cn/ab',
  'e': 'https://hd.fcpx0.cn/ab',
  'f': 'https://hd.fcpx0.cn/ab',
  'g': 'https://api.hydesk.cn',
  'h': 'https://api.hydesk.cn',
  'i': 'https://api.hydesk.cn',
  'j': 'https://api.hydesk.cn',
  'k': 'https://api.hydesk.cn',
  'l': 'https://api.hydesk.cn',
  'm': 'https://hd.fcpx0.cn/ab',
  'n': 'https://api.hydesk.cn',
  'o': 'https://api.hydesk.cn',
  'p': 'https://hd.fcpx0.cn/ab',
  'q': 'https://hd.fcpx0.cn/ab',
  'r': 'https://api.hydesk.cn',
  's': 'https://api.hydesk.cn',
  't': 'https://hd.fcpx0.cn/ab',
  'u': 'https://hd.fcpx0.cn/ab',
  'v': 'https://api.hydesk.cn',
  'w': 'https://api.hydesk.cn',
  'x': 'https://hd.fcpx0.cn/ab',
  'y': 'https://api.hydesk.cn',
  'z': 'https://hd.fcpx0.cn/ab',
};

String _sqPlanOf(String groupCode) {
  final g = groupCode.toLowerCase();
  if (g.contains('专业')) return 'pro';
  if (g.contains('分区') || g.contains('bgp') || g.contains('电信')) return 'zone';
  return 'std';
}

/// 按激活码所属产品组 / 分区下发对应配置（服务器地址、Key、API、功能开关）。
Map<String, dynamic> sqConfigFor(String groupCode, String code) {
  final plan = _sqPlanOf(groupCode);
  if (plan == 'pro') {
    return {
      'rendezvous_server': 'rus.rustpro.cn',
      'relay_server': '',
      'key': kSqCommonKey,
      'api_server': 'https://api.hydesk.cn',
      'features': {
        'file_transfer': true,
        'terminal': true,
        'record': true,
        'multi_monitor': true,
        'audio': true,
        'printer': true,
        'wall16': false,
        'wall32': false,
        'wall64': false,
        'group': false,
        'group9': true,
        'privacy': false,
        'chat': false,
      },
    };
  }
  if (plan == 'zone') {
    final c = code.trim().isEmpty ? 'a' : code.trim().substring(0, 1).toLowerCase();
    return {
      'rendezvous_server': '47.93.90.203',
      'relay_server': '',
      'key': kSqCommonKey,
      'api_server': kSqZoneAb[c] ?? 'https://hd.fcpx0.cn/ab',
      'features': {
        'file_transfer': false,
        'terminal': false,
        'record': false,
        'multi_monitor': false,
        'audio': true,
        'printer': false,
        'wall16': false,
        'wall32': false,
        'wall64': false,
        'group': false,
        'group9': false,
        'privacy': false,
        'chat': false,
      },
    };
  }
  return {
    'rendezvous_server': 'rus1.rustpro.cn',
    'relay_server': '',
    'key': kSqCommonKey,
    'api_server': 'https://api.hydesk.cn',
    'features': {
      'file_transfer': false,
      'terminal': false,
      'record': false,
      'multi_monitor': false,
      'audio': true,
      'printer': false,
      'wall16': false,
      'wall32': false,
      'wall64': false,
      'group': false,
      'group9': false,
      'privacy': false,
      'chat': false,
    },
  };
}
'''

OLD_CONST_BASE = "/// 授权服务地址（nginx 反代到本机授权服务）\nconst kLicenseBase = 'https://hd.fcpx0.cn/license';"
NEW_CONST_BASE = "/// 授权中心（sq.hydesk.cn v2 API）：支持在线支付与三版本授权码。\nconst kLicenseBase = 'https://sq.hydesk.cn/api/v2';"
OLD_CONST_PURCHASE = "const kPurchaseUrl = 'https://1t.8kub.cn';"
NEW_CONST_PURCHASE = "/// 在线购买 / 续费入口（授权中心自带微信 / 支付宝在线支付）\nconst kPurchaseUrl = 'https://sq.hydesk.cn/';"

SQ_POST = r'''  Future<Map<String, dynamic>> _post(String path, Map<String, dynamic> body) async {
    final mid = (body['machine_id'] ?? '').toString();
    final token = (body['token'] ?? '').toString();
    final baseHeaders = <String, String>{
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    };
    if (token.isNotEmpty) baseHeaders['Authorization'] = 'Bearer $token';

    Future<Map<String, dynamic>> call(
        String ep, Map<String, dynamic> payload, String apiKey,
        {String? bearer}) async {
      final h = Map<String, String>.from(baseHeaders);
      h['X-API-Key'] = apiKey;
      if (bearer != null && bearer.isNotEmpty) {
        h['Authorization'] = 'Bearer $bearer';
      }
      late http.Response res;
      try {
        res = await http
            .post(Uri.parse('$kLicenseBase$ep'),
                headers: h, body: jsonEncode(payload))
            .timeout(const Duration(seconds: 12));
      } on TimeoutException {
        throw LicenseException('network', '连接授权服务器超时，请检查网络');
      } catch (e) {
        throw LicenseException('network', '无法连接授权服务器，请检查网络');
      }
      try {
        return jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
      } catch (_) {
        throw LicenseException(
            'server_error', '授权服务器返回异常（${res.statusCode}）');
      }
    }

    if (path == '/api/activate') {
      final code = (body['code'] ?? '').toString().trim();
      final payload = <String, dynamic>{
        'license_key': code,
        'hardware_id': mid,
        'machine_name': await hostname(),
        'client_version': await _version(),
      };
      String lastMsg = '授权码无效或不属于当前版本';
      for (final e in kSqGroupKeys.entries) {
        final r = await call('/client/activate', payload, e.value);
        if (r['success'] == true && r['data'] is Map) {
          final d = Map<String, dynamic>.from(r['data'] as Map);
          final gi = (d['group_info'] is Map)
              ? Map<String, dynamic>.from(d['group_info'] as Map)
              : <String, dynamic>{};
          final groupCode = (gi['group_name'] ?? e.key).toString();
          await _set(_kSqApiKey, e.value);
          await _set(_kSqGroup, groupCode);
          return <String, dynamic>{
            'ok': true,
            'token': (d['token'] ?? '').toString(),
            'expire_at': (d['expire_date'] ?? '').toString(),
            'code': (d['license_key'] ?? code).toString(),
            'plan': _sqPlanOf(groupCode),
            'plan_name': groupCode,
            'config': sqConfigFor(groupCode, code),
            'devices': d['current_activations'] ?? 0,
            'max_devices': d['max_activations'] ?? 0,
            'card_type': groupCode,
          };
        }
        lastMsg = (r['message'] ?? lastMsg).toString();
      }
      throw LicenseException('invalid_code', lastMsg);
    }

    final key = savedSqApiKey.isEmpty ? kSqGroupKeys['std']! : savedSqApiKey;
    if (path == '/api/verify') {
      final r = await call(
          '/client/heartbeat', {'hardware_id': mid}, key, bearer: token);
      if (r['success'] == true && r['data'] is Map) {
        final d = Map<String, dynamic>.from(r['data'] as Map);
        final newTok = (d['token'] ?? token).toString();
        if (newTok.isNotEmpty && newTok != token) await _set(_kToken, newTok);
        final groupCode = _get(_kSqGroup);
        return <String, dynamic>{
          'ok': true,
          'token': newTok,
          'expire_at': (d['expire_date'] ?? savedExpire).toString(),
          'plan': _sqPlanOf(groupCode),
          'plan_name': groupCode,
          'config': sqConfigFor(groupCode, savedCode),
          'devices': d['current_activations'] ?? 0,
          'max_devices': d['max_activations'] ?? 0,
        };
      }
      final err = (r['error'] ?? '').toString().toUpperCase();
      if (err.contains('TOKEN') || err.contains('AUTH')) {
        throw LicenseException(
            'bad_token', (r['message'] ?? '授权凭证失效，请重新激活').toString());
      }
      throw LicenseException(
          'network', (r['message'] ?? '授权校验失败').toString());
    }
    if (path == '/api/deactivate') {
      await call('/client/deactivate', {'hardware_id': mid}, key, bearer: token);
      return {'ok': true};
    }
    // 新授权中心无远程指令通道，直接返回成功避免调用方报错
    return {'ok': true};
  }
'''

OLD_POST_START = '  Future<Map<String, dynamic>> _post(String path, Map<String, dynamic> body) async {'
OLD_POST_END = "    return data;\n  }"


def replace_once(s, old, new, label, hits=1):
    n = s.count(old)
    if n == hits:
        return s.replace(old, new), 1
    if n == 0:
        return s, 0
    raise RuntimeError('%s: expected %d hits, got %d' % (label, hits, n))


def patch_license_client(root):
    path = os.path.join(root, 'license_client.dart')
    if not os.path.isfile(path):
        return 'SKIP license_client.dart'
    s = open(path, encoding='utf-8').read()
    # 只处理定制版授权客户端；上游原版（安卓/iOS 的 mobile/pages）跳过
    if OLD_CONST_BASE not in s and 'const kSqGroupKeys' not in s:
        return 'SKIP license_client.dart (non-custom)'
    total = 0
    if 'const kSqGroupKeys' not in s:
        dart_keys = '\n'.join("  '%s': '%s'," % (k, v) for k, v in SQ_GROUP_KEYS.items())
        block = SQ_CONST_BLOCK.replace('%%SQ_KEYS%%', dart_keys)
        s, n = replace_once(s, OLD_CONST_BASE, block + '\n' + NEW_CONST_BASE,
                            'const base')
        total += n
        s, n = replace_once(s, OLD_CONST_PURCHASE, NEW_CONST_PURCHASE,
                            'purchase url')
        total += n
    if '_kSqApiKey' not in s and s.count("const _kCardType = 'license-cardtype';") == 1:
        s, n = replace_once(s, "const _kCardType = 'license-cardtype';",
                            "const _kCardType = 'license-cardtype';\n"
                            "const _kSqApiKey = 'license-sq-apikey';\n"
                            "const _kSqGroup = 'license-sq-group';",
                            'sq keys')
        total += n
        if s.count("  String get savedCardType => _get(_kCardType);") == 1:
            s, n = replace_once(s,
                                "  String get savedCardType => _get(_kCardType);",
                                "  String get savedCardType => _get(_kCardType);\n"
                                "  String get savedSqApiKey => _get(_kSqApiKey);",
                                'sq getter')
            total += n
    if 'client/activate' not in s:
        i = s.find(OLD_POST_START)
        j = s.find(OLD_POST_END, i) if i > 0 else -1
        if i > 0 and j > i:
            j += len(OLD_POST_END)
            s = s[:i] + SQ_POST.rstrip() + s[j:]
            total += 1
    if total:
        open(path, 'w', encoding='utf-8', newline='\n').write(s)
    return 'PATCH license_client.dart %d' % total


PAY_BTN_ACTIVATE = r'''          const SizedBox(height: 2),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              TextButton(
                onPressed: () => gotoShop(context),
                child: Text('在线购买',
                    style: TextStyle(fontSize: 12.5, color: _LC.blue)),
              ),
              TextButton(
                onPressed: () => gotoRenew(context),
                child: Text('续费已有授权',
                    style: TextStyle(fontSize: 12.5, color: _LC.blue)),
              ),
            ],
          ),
'''
ANCHOR_ACTIVATE = "          const SizedBox(height: 10),\n          // 激活前也要能退出：不能强制用户激活了才能关软件"


def patch_license_page(root):
    path = os.path.join(root, 'license_page.dart')
    if not os.path.isfile(path):
        return 'SKIP license_page.dart'
    s = open(path, encoding='utf-8').read()
    n = 0
    if '在线购买' not in s and s.count(ANCHOR_ACTIVATE) == 1:
        s, n = replace_once(s, ANCHOR_ACTIVATE,
                            PAY_BTN_ACTIVATE + ANCHOR_ACTIVATE,
                            'activate pay button')
        if n:
            open(path, 'w', encoding='utf-8', newline='\n').write(s)
    return 'PATCH license_page.dart %d' % n


PAY_BTN_DETAIL = r'''                      TextButton(
                        onPressed: () => gotoRenew(ctx, code: _c.savedCode),
                        child: Text('在线续费',
                            style: TextStyle(fontSize: 12, color: _C.blue)),
                      ),
'''
ANCHOR_DETAIL = "                      // 2026-11-21：恢复「兑换附加包」入口（用户要求）"


def patch_client_home(root):
    path = os.path.join(root, 'client_home_page.dart')
    if not os.path.isfile(path):
        return 'SKIP client_home_page.dart'
    s = open(path, encoding='utf-8').read()
    n = 0
    if "Text('在线续费'" not in s and s.count(ANCHOR_DETAIL) == 1:
        s, n = replace_once(s, ANCHOR_DETAIL,
                            PAY_BTN_DETAIL + ANCHOR_DETAIL,
                            'desktop detail pay button')
        if n:
            open(path, 'w', encoding='utf-8', newline='\n').write(s)
    return 'PATCH client_home_page.dart %d' % n


def patch_mobile_detail(root):
    path = os.path.join(root, 'license_page.dart')
    if not os.path.isfile(path):
        return 'SKIP mobile detail'
    s = open(path, encoding='utf-8').read()
    n = 0
    if "Text('在线续费'" not in s:
        anchor = "                          // 2026-11-21：恢复「兑换附加包」入口（用户要求）"
        btn = r'''                          TextButton(
                            onPressed: () => gotoRenew(ctx, code: c.savedCode),
                            child: Text('在线续费',
                                style: TextStyle(fontSize: 12, color: _LC.blue)),
                          ),
'''
        if s.count(anchor) == 1:
            s, n = replace_once(s, anchor, btn + anchor, 'mobile detail pay button')
            if n:
                open(path, 'w', encoding='utf-8', newline='\n').write(s)
    return 'PATCH mobile detail %d' % n


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    # 兼容 Windows/Mac/Android/iOS 各端构建目录：对所有同名副本统一打补丁
    dirs = [root]
    for sub in ('ui', 'flutter/lib/desktop/pages', 'flutter/lib/mobile/pages',
                'lib/desktop/pages', 'lib/mobile/pages'):
        p = os.path.join(root, sub)
        if os.path.isdir(p):
            dirs.append(p)
    seen = set()
    for d in dirs:
        d = os.path.abspath(d)
        if d in seen:
            continue
        seen.add(d)
        if os.path.isfile(os.path.join(d, 'license_client.dart')):
            print(d, patch_license_client(d), patch_license_page(d),
                  patch_client_home(d), patch_mobile_detail(d))
    print('SQ_AUTH_PATCH_OK')


if __name__ == '__main__':
    main()
