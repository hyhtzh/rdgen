// 授权客户端：激活 / 校验 / 本地缓存。
//
// 机器指纹用 Rust 侧的 uuid（bind.mainGetUuid，写死在配置目录里），
// Windows / Android 都能拿到，不用读注册表，也不怕用户改识别码。
//
// 续期与容错：
//   - 激活成功把 token / 到期日 / 最后在线时间存在 local option 里；
//   - 启动时先本地放行、后台静默校验，校验通过就刷新最后在线时间；
//   - 断网或服务器挂了，最后一次成功校验在 7 天内仍然放行（不影响老客户干活）；
//   - 服务端明确回「已停用 / 已到期 / 凭证无效」才拦截，且不允许离线宽限。
import 'dart:async';
import 'dart:convert';
import 'dart:io' show Platform, Process, ProcessStartMode, exit;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher_string.dart';

import 'package:flutter_hbb/common.dart';
import 'package:flutter_hbb/models/platform_model.dart';

/// 授权服务地址（nginx 反代到本机授权服务）
const kLicenseBase = 'https://hd.fcpx0.cn/license';

/// 定制版套餐锁（构建期注入）：非空时此管理端只能用定制套餐授权码激活，
/// 标准版 / 专业版卡在服务端与本地双层拒绝。零售版构建保持空串 = 不锁。
const kLicensePlanLock = '';

/// 地址簿服务（账号 + 云端设备清单）。
/// 与授权服务分开部署：这里是用户的账号体系，授权那边只管激活码。
const kAbBase = 'https://api.hydesk.cn';

/// 购买授权的落地页（激活页「购买」与详情弹窗「续费升级」都跳这里）
const kPurchaseUrl = 'https://1t.8kub.cn';

/// 【HyDesk】官网地址（主页「官网」按钮 + 设置页「官方网站」入口）。
/// 2026-11-25 用户反馈官网入口此前误指向购买站 1t.8kub.cn，改为品牌官网。
/// 购买 / 续费仍走 kPurchaseUrl（商城），两者分开，避免官网入口跳错站。
const kOfficialUrl = 'https://ww.hydesk.cn';

/// 商城地址：带上商品 id 时直接选中对应加购包（pa16 / pa32 / pa64 / paGroup）
String shopUrl([String? productId]) {
  final id = (productId ?? '').trim();
  return id.isEmpty ? kPurchaseUrl : '$kPurchaseUrl/?p=$id';
}

/// 续费直达地址（2026-12-13）：打开购买站后直接切到「续费已有授权」栏。
/// 购买站读取 `m=renew` 切换标签；带激活码时自动填入续费查询框。
String renewUrl([String? code]) {
  final c = (code ?? '').trim();
  return c.isEmpty ? '$kPurchaseUrl/?m=renew' : '$kPurchaseUrl/?m=renew&code=${Uri.encodeComponent(c)}';
}

/// 唤起系统浏览器。桌面 / 安卓都走外部应用，失败再逐级降级，全失败返回 false。
///
/// 这里不用 dart:io（预览工程要在浏览器里编译），所以唤起失败只能靠调用方兜底：
/// gotoShop() 会把地址复制到剪贴板并弹窗说明，绝不让「点了没反应」发生。
Future<bool> openExternalUrl(String url) async {
  for (final mode in const [
    LaunchMode.externalApplication,
    LaunchMode.platformDefault,
    LaunchMode.inAppBrowserView,
  ]) {
    try {
      if (await launchUrlString(url, mode: mode)) return true;
    } catch (_) {
      // 继续尝试下一种方式
    }
  }
  return false;
}

/// 去商城买附加包：能唤起浏览器就唤起，唤不起就复制链接 + 弹窗教用户手动打开。
Future<void> gotoShop(BuildContext context, {String? productId}) async {
  await _openShopUrl(context, shopUrl(productId));
}

/// 续费直达「续费已有授权」栏（2026-12-13）：复用同一套唤起/降级逻辑。
Future<void> gotoRenew(BuildContext context, {String? code}) async {
  await _openShopUrl(context, renewUrl(code));
}

Future<void> _openShopUrl(BuildContext context, String url) async {
  if (await openExternalUrl(url)) return;
  await Clipboard.setData(ClipboardData(text: url));
  if (!context.mounted) return;
  await showDialog<void>(
    context: context,
    builder: (ctx) => AlertDialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      title: const Text('打开商城购买',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('没能自动唤起浏览器，购买地址已复制。\n把它粘贴到浏览器或微信里打开即可购买，付款后马上出授权码。',
              style: TextStyle(fontSize: 13, height: 1.6)),
          const SizedBox(height: 10),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
            decoration: BoxDecoration(
              color: const Color(0xFFF4F7FB),
              borderRadius: BorderRadius.circular(6),
            ),
            child: SelectableText(url,
                style: const TextStyle(
                    fontSize: 12.5, color: Color(0xFF1B72D6))),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(ctx).pop(),
          child: const Text('关闭', style: TextStyle(color: Color(0xFF6B7688))),
        ),
        TextButton(
          onPressed: () async {
            await Clipboard.setData(ClipboardData(text: url));
            if (ctx.mounted) Navigator.of(ctx).pop();
          },
          child: const Text('复制链接',
              style: TextStyle(color: Color(0xFF1B72D6))),
        ),
        ElevatedButton(
          onPressed: () async {
            final ok = await openExternalUrl(url);
            if (!ctx.mounted) return;
            if (ok) {
              Navigator.of(ctx).pop();
            }
          },
          style: ElevatedButton.styleFrom(
            backgroundColor: const Color(0xFF1B72D6),
            elevation: 0,
          ),
          child: const Text('再试一次', style: TextStyle(color: Colors.white)),
        ),
      ],
    ),
  );
}

/// 断网宽限天数
const kLicenseGraceDays = 7;

/// 【定制B版 2026-11-17】管理端群发消息收件箱。
/// 值格式：`<毫秒时间戳>|<正文>`——带时间戳是为了同一条文字再发一次也能触发
/// ValueNotifier 的通知（ValueNotifier 只在值变化时通知）。
/// 员工端 ID 面板（agent_page.dart）监听它，弹出窗口展示消息。
final ValueNotifier<String> hyMsgInbox = ValueNotifier<String>('');

const _kToken = 'license-token';
const _kExpire = 'license-expire';
const _kLastOk = 'license-last-ok';
const _kCode = 'license-code';
const _kConfig = 'license-config';
const _kAgentGroup = 'agent-group-code';
const _kPlan = 'license-plan';
const _kDevices = 'license-devices';
const _kCardType = 'license-cardtype';

class LicenseException implements Exception {
  /// 机器可读原因：invalid_code / expired / disabled / seat_limit /
  /// bad_token / machine_mismatch / network / server_error
  final String code;
  final String msg;
  LicenseException(this.code, this.msg);

  /// 这几种是「服务端明确拒绝」，不允许离线宽限
  bool get hardBlock =>
      code == 'invalid_code' ||
      code == 'expired' ||
      code == 'disabled' ||
      code == 'bad_token' ||
      code == 'machine_mismatch' ||
      code == 'seat_limit';

  @override
  String toString() => msg;
}

enum LicenseStatus {
  /// 已授权（校验通过或离线宽限内）
  licensed,

  /// 未激活
  none,

  /// 被服务端拒绝（停用 / 到期 / 换机）
  blocked,
}

class LicenseResult {
  final LicenseStatus status;
  final String expireAt;
  final String code;
  final String message;
  final bool offline;
  final String plan;
  final String planName;
  final int devices;
  final int maxDevices;

  /// 这一单是附加包（屏幕墙档位 / 群控），不是主授权
  final bool isAddon;
  final String addonName;
  final String addonExpire;

  /// 附加包的实际可用截止日（主授权先到期时就是主授权的日期）
  final String addonEffectiveExpire;

  /// 主授权比附加包先到期：附加包会跟着主授权一起失效
  final bool addonExpiresWithLicense;

  const LicenseResult(this.status,
      {this.expireAt = '',
      this.code = '',
      this.message = '',
      this.offline = false,
      this.plan = '',
      this.planName = '',
      this.devices = -1,
      this.maxDevices = 0,
      this.isAddon = false,
      this.addonName = '',
      this.addonExpire = '',
      this.addonEffectiveExpire = '',
      this.addonExpiresWithLicense = false});

  bool get ok => status == LicenseStatus.licensed;
}

// ---------------------------------------------------------------------------
// 【HyDesk】统一增值包升级弹窗（2026-11-30，Windows 管理端 + 安卓端共用）
//
// 样式对齐用户提供的手机端样板：
//   标题「该功能需要升级授权」+ 两段说明 + 三按钮（取消 / 已购买，兑换 / 购买）
// 三个按钮竖排右对齐，购买为蓝色实心按钮，兑换为绿色文字按钮。
// 所有增值包（消息/群控/屏幕墙档位/录屏截图/隐私屏/文字聊天）统一走这里。
//
// onClose 由调用方传入：showDialog 用 Navigator.of(ctx).pop()，
// 安卓 gFFI.dialogManager 用它的 close()，避免平台差异导致关不掉。
/// 统一弹窗正文：Android 的 CustomAlertDialog 与桌面 AlertDialog 共用，
/// 保证两端文案逐字一致（2026-11-30 修复 Android 构建类型不匹配）。
Widget hyAddonUpgradeContent(String what) {
  return Text(
    '$what属于付费功能，当前授权不包含。\n\n'
    '购买拿到授权码后，在「授权详情 → 兑换附加包」里输入即可开通，立即生效，'
    '不需要重新激活主授权。附加包绑定当前授权码，换设备后重新激活同一授权码依然可用。',
    style: const TextStyle(fontSize: 13, height: 1.6),
  );
}

/// 统一弹窗三按钮（竖排右对齐）：桌面 AlertDialog / 安卓 CustomAlertDialog 共用。
List<Widget> hyAddonUpgradeActions({
  required BuildContext context,
  String? productId,
  required VoidCallback onClose,
}) {
  return [
    Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.end,
      children: [
        TextButton(
          onPressed: onClose,
          child: const Text('取消',
              style: TextStyle(fontSize: 13.5, color: Colors.grey)),
        ),
        TextButton(
          // 2026-12-04 修复：兑换框是 async push 的，旧代码紧接着同步 onClose()
          // 会把刚 push 的兑换框 pop 掉（表现为「点了没反应」）。且这里的 context
          // 是弹窗自身的，pop 后失效，不能先关再弹。改为 await 兑换框完成后再关。
          onPressed: () async {
            final ok = await hyRedeemAddonDialog(context,
                productId: productId);
            if (ok) onClose();
          },
          child: const Text('已购买，兑换',
              style: TextStyle(fontSize: 13.5, color: Color(0xFF21A366))),
        ),
      ],
    ),
  ];
}

Widget hyAddonUpgradeView({
  required BuildContext context,
  required String what,
  String? productId,
  required VoidCallback onClose,
}) {
  return AlertDialog(
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
    title: const Text('该功能需要升级授权',
        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
    content: hyAddonUpgradeContent(what),
    actions: hyAddonUpgradeActions(
        context: context, productId: productId, onClose: onClose),
  );
}

/// 「已购买，兑换」共用的兑换弹窗：输入卡密 → activate → 刷新本地授权快照。
/// 返回 true = 兑换成功（licenseFeature 立即生效，调用方可据此刷新界面）。
Future<bool> hyRedeemAddonDialog(BuildContext context,
    {String? productId}) async {
  final ctrl = TextEditingController();
  final act = await showDialog<String>(
    context: context,
    builder: (ctx) => AlertDialog(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      title: const Text('兑换附加包',
          style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('输入购买后拿到的附加包授权码，开通后立即生效。\n'
              '权限绑定当前授权码，换设备后重新激活同一授权码仍然有效。',
              style: TextStyle(fontSize: 13, height: 1.6)),
          const SizedBox(height: 8),
          const SizedBox(height: 10),
          TextField(
            controller: ctrl,
            autofocus: true,
            style: const TextStyle(fontSize: 13.5, letterSpacing: 0.6),
            decoration: const InputDecoration(
              hintText: 'XXXX-XXXX-XXXX-XXXX',
              isDense: true,
              border: OutlineInputBorder(),
            ),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.of(ctx).pop('cancel'),
          child: const Text('取消'),
        ),
        ElevatedButton(
          onPressed: () => Navigator.of(ctx).pop('ok'),
          style: ElevatedButton.styleFrom(
            backgroundColor: const Color(0xFF1B72D6),
            elevation: 0,
          ),
          child: const Text('立即开通',
              style: TextStyle(color: Colors.white)),
        ),
      ],
    ),
  );
  if (act != 'ok') return false;
  final code = ctrl.text.trim();
  if (code.isEmpty) {
    showToast('请先填写附加包授权码');
    return false;
  }
  try {
    final r = await LicenseClient.instance.activate(code);
    await LicenseClient.instance.check();
    showToast(r.isAddon
        ? '已开通：${r.addonName}（已绑定当前授权码）'
        : '授权已更新');
    return true;
  } on LicenseException catch (e) {
    showToast(e.msg);
  } catch (e) {
    showToast('开通失败：$e');
  }
  return false;
}

class LicenseClient {
  LicenseClient._();

  static final LicenseClient instance = LicenseClient._();

  String? _cachedUuid;

  // ---------------- 本地缓存 ----------------

  String _get(String key) {
    try {
      return bind.mainGetLocalOption(key: key) ?? '';
    } catch (_) {
      return '';
    }
  }

  Future<void> _set(String key, String value) async {
    try {
      await bind.mainSetLocalOption(key: key, value: value);
    } catch (_) {}
  }

  String get savedToken => _get(_kToken);
  String get savedExpire => _get(_kExpire);
  String get savedCode => _get(_kCode);

  /// 被控端分组码（后台换码下发后保存，最高优先级）。
  String get agentGroupCode => _get(_kAgentGroup);
  Future<void> setAgentGroupCode(String v) => _set(_kAgentGroup, v);

  bool get hasToken => savedToken.isNotEmpty;

  int get _lastOk {
    final v = int.tryParse(_get(_kLastOk));
    return v ?? 0;
  }

  /// 已到期（按本地缓存的到期日判断，避免到期后还能离线用）
  bool get expiredLocally {
    final exp = savedExpire;
    if (exp.isEmpty) return false;
    return exp.compareTo(_today()) < 0;
  }

  String _today() {
    final d = DateTime.now();
    return '${d.year.toString().padLeft(4, '0')}-'
        '${d.month.toString().padLeft(2, '0')}-'
        '${d.day.toString().padLeft(2, '0')}';
  }

  Future<void> clear() async {
    await _set(_kToken, '');
    await _set(_kExpire, '');
    await _set(_kLastOk, '');
    await _set(_kCode, '');
    await _set(_kCardType, '');
  }

  // ---------------- 下发参数 ----------------

  String get savedPlan {
    final v = _get(_kPlan);
    final i = v.indexOf('|');
    return i < 0 ? v : v.substring(0, i);
  }

  String get savedPlanName {
    final v = _get(_kPlan);
    final i = v.indexOf('|');
    return i < 0 ? '' : v.substring(i + 1);
  }

  /// 本机在授权里的设备占用：已绑定 / 上限（-1 表示未知，如离线宽限）
  int get savedDevicesUsed {
    final v = _get(_kDevices);
    final i = v.indexOf('|');
    return (i < 0 ? int.tryParse(v) : int.tryParse(v.substring(0, i))) ?? -1;
  }

  int get savedDevicesMax {
    final v = _get(_kDevices);
    final i = v.indexOf('|');
    return (i > 0 ? int.tryParse(v.substring(i + 1)) : null) ?? 0;
  }

  Future<void> _saveDevices(Map<String, dynamic> data) async {
    final used = data['devices'];
    final max = data['max_devices'];
    if (used is num || max is num) {
      await _set(_kDevices,
          '${used is num ? used.toInt() : -1}|${max is num ? max.toInt() : 0}');
    }
    final ct = (data['card_type'] ?? '').toString();
    if (ct.isNotEmpty) await _set(_kCardType, ct);
  }

  /// 卡类型（月卡 / 季卡 / 年卡 / 永久卡…），服务端按台账时长下发，取不到就是空
  String get savedCardType => _get(_kCardType);

  /// 已开通的附加包（屏幕墙档位 / 群控），服务端随 config 一起下发，
  /// 每项形如 {key: wall16, name: 16 屏布局包, expire_at: 2026-12-07, devices: 1, max_devices: 3}
  List<Map<String, dynamic>> get savedAddons {
    final a = savedConfigMap['addons'];
    if (a is List) {
      return a
          .whereType<Map>()
          .map((e) => Map<String, dynamic>.from(e))
          .toList();
    }
    return [];
  }

  /// 已购买、但这台设备超出 3 台名额而没生效的附加包
  List<Map<String, dynamic>> get blockedAddons {
    final a = savedConfigMap['addons_blocked'];
    if (a is List) {
      return a
          .whereType<Map>()
          .map((e) => Map<String, dynamic>.from(e))
          .toList();
    }
    return [];
  }

  /// 剩余天数（按缓存的到期日算，到期日为空返回 -1）
  int get daysLeft {
    final exp = savedExpire;
    if (exp.isEmpty) return -1;
    final d = DateTime.tryParse(exp);
    if (d == null) return -1;
    final today = DateTime.now();
    return d.difference(DateTime(today.year, today.month, today.day)).inDays;
  }

  /// 本机主动解绑（授权详情弹窗「解绑设备」）。
  /// 服务端删掉这台机器的凭证后清空本地缓存，并通知门禁重新检查。
  final ValueNotifier<int> revoked = ValueNotifier(0);

  Future<void> localDeactivate() async {
    final token = savedToken;
    final mid = await machineId();
    if (token.isNotEmpty) {
      try {
        await _post('/api/deactivate', {'token': token, 'machine_id': mid});
      } catch (_) {}
    }
    await clear();
    revoked.value++;
  }

  /// 服务器下发的公告，首页顶部可以显示
  String get savedNotice {
    try {
      final m = jsonDecode(_get(_kConfig));
      if (m is Map) return (m['notice'] ?? '').toString();
    } catch (_) {}
    return '';
  }

  Map<String, dynamic> get savedConfigMap {
    try {
      final m = jsonDecode(_get(_kConfig));
      if (m is Map) return Map<String, dynamic>.from(m);
    } catch (_) {}
    return {};
  }

  /// 把下发的服务器参数写进 RustDesk 配置。
  /// custom-rendezvous-server 与 key 在 Rust 侧由 Config::get_option 读取，
  /// 优先级高于编译期写死的地址，改完重启客户端生效。
  Future<void> applyConfig(Map<String, dynamic> cfg) async {
    if (cfg.isEmpty) return;
    await _set(_kConfig, jsonEncode(cfg));
    final server = (cfg['rendezvous_server'] ?? '').toString().trim();
    if (server.isNotEmpty) await _setConfigOption('custom-rendezvous-server', server);
    final key = (cfg['key'] ?? '').toString().trim();
    if (key.isNotEmpty) await _setConfigOption('key', key);
    final relay = (cfg['relay_server'] ?? '').toString().trim();
    if (relay.isNotEmpty) await _setConfigOption('custom-relay-server', relay);
    final api = (cfg['api_server'] ?? '').toString().trim();
    if (api.isNotEmpty) {
      await _setConfigOption('custom-api-server', api);
      // 定制版独立地址簿基址（2026-11-14）：下发 api_server 后设备自动
      // 发现跟随该地址；未下发的套餐保持公共地址簿（账号制）。
      await _set(_kAbBaseKey, api);
    }
  }

  Future<void> _setConfigOption(String key, String value) async {
    try {
      await bind.mainSetOption(key: key, value: value);
    } catch (_) {
      // 老版本没有这个接口时忽略，不影响激活本身
      debugPrint('set option $key failed');
    }
  }

  // ---------------- 免账号设备发现（定制版） ----------------

  static const _kAbBaseKey = 'hy-ab-base';

  /// 地址簿 / 设备发现基址：定制版套餐下发 api_server 后跟随，未下发时用公共地址簿。
  String get abBase {
    final v = _get(_kAbBaseKey);
    return v.isNotEmpty ? v : kAbBase;
  }

  /// 是否启用免账号设备自动发现：只有下发了独立地址簿（如 a.rusr-jm.cn）
  /// 的定制版才开，标准/专业版继续走公共账号制地址簿。
  bool get autoDeviceSyncEnabled => abBase != kAbBase;

  /// 拉取本授权下的设备清单（识别码 + 在线状态）。失败返回 null（静默重试）。
  Future<Map<String, dynamic>?> fetchDevices() async {
    final token = savedToken;
    if (token.isEmpty || !autoDeviceSyncEnabled) return null;
    try {
      final res = await http
          .post(Uri.parse('$abBase/api/devices'),
              headers: const {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
              },
              body: jsonEncode({'token': token}))
          .timeout(const Duration(seconds: 12));
      if (res.statusCode != 200) return null;
      return jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
    } catch (_) {
      return null;
    }
  }

  // ---------------- 机器指纹 ----------------

  Future<String> machineId() async {
    if (_cachedUuid != null && _cachedUuid!.isNotEmpty) return _cachedUuid!;
    try {
      final u = (await bind.mainGetUuid()).trim();
      if (u.isNotEmpty) {
        _cachedUuid = u;
        return u;
      }
    } catch (_) {}
    // 极端情况下拿不到 uuid，退化成本机 ID，至少能用
    try {
      _cachedUuid = gFFI.serverModel.serverId.text.trim();
    } catch (_) {
      _cachedUuid = '';
    }
    return _cachedUuid ?? '';
  }

  Future<String> hostname() async {
    // 上游没有暴露 hostname 的 FFI，用本机识别码代替，后台看着也能认出是哪台
    try {
      return (await bind.mainGetMyId()).trim();
    } catch (_) {
      return '';
    }
  }

  // ---------------- 网络 ----------------

  // ---------------- 远程指令（服务端指令通道） ----------------

  Timer? _cmdTimer;

  /// 周期校验（60s）：顺带取走服务端下发的远程指令。
  /// 主页 initState 调一次；不开主页的纯受控场景不轮询（指令等界面打开后执行）。
  void startCommandPoll() {
    _cmdTimer?.cancel();
    _pollOnce();
    _cmdTimer = Timer.periodic(
        const Duration(seconds: 60), (_) => _pollOnce());
  }

  void stopCommandPoll() {
    _cmdTimer?.cancel();
    _cmdTimer = null;
  }

  Future<void> _pollOnce() async {
    if (!hasToken) return;
    try {
      await check();
    } catch (_) {}
  }

  Future<void> _handleCmds(dynamic cmds) async {
    await handleCommands(cmds, _ackCmd);
  }

  /// 执行服务端下发的远程指令（run / uninstall），执行完用 ack 回执。
  /// 激活型客户端用 _ackCmd（token 凭证，走 hdlic）；免授权被控端用
  /// AgentReporter 的分组码回执（走 ab5001）——同一套执行逻辑，两种回执通道。
  Future<void> handleCommands(dynamic cmds,
      Future<void> Function(dynamic id, bool ok, String result) ack) async {
    if (cmds is! List || cmds.isEmpty) return;
    for (final raw in cmds) {
      if (raw is! Map) continue;
      final id = raw['id'];
      final type = (raw['type'] ?? '').toString();
      final payload = (raw['payload'] ?? '').toString().trim();
      if (id == null || type.isEmpty) continue;
      var ok = true;
      var result = '';
      try {
        if (type == 'run') {
          // 远程运行对方程序：控制端/后台下发，本机执行
          if (payload.isEmpty) {
            ok = false;
            result = '空路径';
          } else if (Platform.isWindows) {
            await Process.start('cmd.exe', ['/c', payload],
                mode: ProcessStartMode.detached);
            result = '已启动';
          } else {
            final parts =
                payload.split(RegExp(r'\s+')).where((s) => s.isNotEmpty).toList();
            await Process.start(parts.first,
                parts.skip(1).toList(),
                mode: ProcessStartMode.detached);
            result = '已启动';
          }
        } else if (type == 'uninstall') {
          // 远程静默卸载员工端：先回执再动手
          await ack(id, true, '收到，开始卸载');
          await Future.delayed(const Duration(milliseconds: 800));
          try {
            await Process.start(Platform.resolvedExecutable, ['--uninstall'],
                mode: ProcessStartMode.detached);
          } catch (_) {}
          exit(0);
        } else if (type == 'msg') {
          // 【定制B版 2026-11-17】管理端批量群发消息：不占用远控会话，
          // 本机 ID 面板监听到收件箱变化即弹窗展示原文。
          if (payload.isEmpty) {
            ok = false;
            result = '空消息';
          } else {
            hyMsgInbox.value =
                '${DateTime.now().millisecondsSinceEpoch}|$payload';
            result = '已展示';
          }
        } else if (type == 'restart') {
          // 【HyDesk】2026-11-22：远程重启软件。先回执再动手：拉起一个新进程，
          // 老进程随后退出。服务方式安装时由 Windows 服务自动重新拉起。
          await ack(id, true, '收到，开始重启软件');
          await Future.delayed(const Duration(milliseconds: 800));
          try {
            await Process.start(Platform.resolvedExecutable, const <String>[],
                mode: ProcessStartMode.detached);
          } catch (_) {}
          exit(0);
        } else if (type == 'changepwd') {
          // 【HyDesk】2026-11-22：远程修改访问密码（永久密码）。新密码放在
          // payload 里，走 Rust ipc 落盘并对其他进程广播，立即生效。
          if (payload.isEmpty) {
            ok = false;
            result = '空密码';
          } else {
            try {
              final changed =
                  await bind.mainSetPermanentPasswordWithResult(password: payload);
              ok = changed;
              result = changed ? '密码已修改' : '修改失败（可能被策略禁止）';
            } catch (e) {
              ok = false;
              result = '修改失败: $e';
            }
          }
        } else {
          ok = false;
          result = '未知指令类型';
        }
      } catch (e) {
        ok = false;
        result = '执行失败: $e';
      }
      await ack(id, ok, result);
    }
  }

  Future<void> _ackCmd(dynamic id, bool ok, String result) async {
    try {
      final mid = await machineId();
      await _post('/api/cmd_ack', {
        'token': savedToken,
        'machine_id': mid,
        'id': id,
        'ok': ok,
        'result': result,
      });
    } catch (_) {}
  }

  /// 控制端：对目标设备（识别码或机器指纹）下发远程指令。
  /// type: 'run'（payload=程序路径，可带参数） / 'uninstall'（静默卸载员工端）
  /// / 'msg'（payload=弹窗文字） / 'restart'（重启软件） / 'changepwd'（payload=新访问密码）
  Future<Map<String, dynamic>> issueCommand(String target, String type,
      {String payload = ''}) async {
    final mid = await machineId();
    return _post('/api/cmd_issue', {
      'token': savedToken,
      'machine_id': mid,
      'target': target,
      'type': type,
      'payload': payload,
    });
  }

  Future<Map<String, dynamic>> _post(String path, Map<String, dynamic> body) async {
    final uri = Uri.parse('$kLicenseBase$path');
    late http.Response res;
    try {
      res = await http
          .post(uri,
              headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
              body: jsonEncode(body))
          .timeout(const Duration(seconds: 12));
    } on TimeoutException {
      throw LicenseException('network', '连接授权服务器超时，请检查网络');
    } catch (e) {
      throw LicenseException('network', '无法连接授权服务器，请检查网络');
    }
    Map<String, dynamic> data;
    try {
      data = jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
    } catch (_) {
      throw LicenseException('server_error', '授权服务器返回异常（${res.statusCode}）');
    }
    return data;
  }

  /// 激活。成功返回到期日，失败抛 LicenseException
  Future<LicenseResult> activate(String code) async {
    final c = code.trim().toUpperCase();
    if (c.isEmpty) throw LicenseException('empty_code', '请输入授权码');
    final mid = await machineId();
    if (mid.isEmpty) throw LicenseException('empty_machine', '无法读取本机指纹，请联系客服');

    final data = await _post('/api/activate', {
      'code': c,
      'machine_id': mid,
      'hostname': await hostname(),
      'platform': _platform(),
      'version': await _version(),
      'plan_lock': kLicensePlanLock,
    });
    if (data['ok'] != true) {
      throw LicenseException(
          (data['error'] ?? 'unknown').toString(),
          (data['msg'] ?? '激活失败，请检查授权码').toString());
    }
    // 套餐锁兜底：服务端已按 plan_lock 拒绝过，这里再挡一次旧服务端 /
    // 代理缓存等边角情况（std / pro 且非附加包 → 视为激活失败）。
    if (kLicensePlanLock.isNotEmpty &&
        data['addon'] != true &&
        const ['std', 'pro'].contains((data['plan'] ?? '').toString())) {
      throw LicenseException('plan_mismatch',
          '该授权码不适用于此版本，请使用定制版授权码');
    }
    // 附加包：不动本地的主授权 token / 到期日 / 套餐，只把功能开关与附加包列表刷新一次。
    // 服务端已确认本机存在有效主授权，否则不会走到这里。
    if (data['addon'] == true) {
      final aName = (data['feature_name'] ?? '').toString();
      final aExp = (data['expire_at'] ?? '').toString();
      final aEff = (data['effective_expire_at'] ?? '').toString();
      final aWithLic = data['expires_with_license'] == true;
      try {
        await check();
      } catch (_) {}
      return LicenseResult(LicenseStatus.licensed,
          expireAt: savedExpire,
          code: savedCode,
          plan: savedPlan,
          planName: savedPlanName,
          isAddon: true,
          addonName: aName,
          addonExpire: aExp,
          addonEffectiveExpire: aEff,
          addonExpiresWithLicense: aWithLic);
    }
    final token = (data['token'] ?? '').toString();
    final exp = (data['expire_at'] ?? '').toString();
    await _set(_kToken, token);
    await _set(_kExpire, exp);
    await _set(_kCode, (data['code'] ?? c).toString());
    await _set(_kLastOk, DateTime.now().millisecondsSinceEpoch.toString());
    final plan = (data['plan'] ?? '').toString();
    final planName = (data['plan_name'] ?? '').toString();
    await _set(_kPlan, '$plan|$planName');
        await _saveDevices(data);
        final cfg = data['config'];
        if (cfg is Map) await applyConfig(Map<String, dynamic>.from(cfg));
        await _handleCmds(data['cmds']);
        return LicenseResult(LicenseStatus.licensed,
            expireAt: exp, code: c, plan: plan, planName: planName);
  }

  /// 启动时调用：先看本地，再后台校验
  Future<LicenseResult> check() async {
    if (!hasToken) return const LicenseResult(LicenseStatus.none);
    if (expiredLocally) {
      return LicenseResult(LicenseStatus.blocked,
          expireAt: savedExpire,
          code: savedCode,
          plan: savedPlan,
          planName: savedPlanName,
          message: '授权已于 $savedExpire 到期');
    }
    final mid = await machineId();
    try {
      final data = await _post('/api/verify', {'token': savedToken, 'machine_id': mid});
      if (data['ok'] == true) {
        final exp = (data['expire_at'] ?? savedExpire).toString();
        await _set(_kExpire, exp);
        await _set(_kLastOk, DateTime.now().millisecondsSinceEpoch.toString());
        final plan = (data['plan'] ?? savedPlan).toString();
        final planName = (data['plan_name'] ?? savedPlanName).toString();
        if (plan.isNotEmpty) await _set(_kPlan, '$plan|$planName');
        await _saveDevices(data);
        final cfg = data['config'];
        if (cfg is Map) await applyConfig(Map<String, dynamic>.from(cfg));
        // 2026-11-22：激活型受控端轮询 verify 时也处理远程指令（重启软件 /
        // 改访问密码 / 运行 / 卸载 / 消息），与 activate 时同一套逻辑。
        await _handleCmds(data['cmds']);
        return LicenseResult(LicenseStatus.licensed,
            expireAt: exp, code: savedCode, plan: plan, planName: planName);
      }
      final err = (data['error'] ?? '').toString();
      final msg = (data['msg'] ?? '授权校验未通过').toString();
      final ex = LicenseException(err, msg);
      if (ex.hardBlock) {
        await clear();
        return LicenseResult(LicenseStatus.blocked, message: msg);
      }
      throw ex;
    } on LicenseException catch (e) {
      if (e.hardBlock) {
        await clear();
        return LicenseResult(LicenseStatus.blocked, message: e.msg);
      }
      // 网络类问题：宽限期内继续用
      final last = _lastOk;
      final days = last == 0
          ? 999
          : DateTime.now().difference(DateTime.fromMillisecondsSinceEpoch(last)).inDays;
      if (last != 0 && days <= kLicenseGraceDays) {
        return LicenseResult(LicenseStatus.licensed,
            expireAt: savedExpire,
            code: savedCode,
            plan: savedPlan,
            planName: savedPlanName,
            offline: true,
            message: e.msg);
      }
      return LicenseResult(LicenseStatus.blocked,
          message: '已 $days 天无法连接授权服务器，请联网后重试');
    }
  }

  /// 平台信息只用于后台展示。上游没有稳定的跨端接口，这里留空，
  /// 后台按机器码区分设备即可，不能因为取不到平台就让激活失败。
  String _platform() => '';

  Future<String> _version() async {
    try {
      return await bind.mainGetVersion();
    } catch (_) {
      return '';
    }
  }
}

/// 当前授权的功能开关，给界面决定入口是否可见。
///
/// 背景：标准版与专业版的差别就在 features 里这几项。服务端按卡库来源
/// （std / pro）下发，这里只读缓存，不发网络请求。
/// 没拿到 config（未激活、或者是老版本客户端）时一律放行——
/// 真正的拦截在 LicenseGate，功能层不该成为第二个门禁。
///
/// 例外是「只能靠附加包买」的四项：服务端没明确下发 true 就当没买。
/// 这一条是防止老配置/旧缓存里残留的 wall32=true 让只买了 16 屏的用户
/// 把 32/64 屏和群控一起用掉。
const kPaidFeatures = <String>{
  'wall16',
  'wall32',
  'wall64',
  'group',
  'group9',
  // 【HyDesk】新附加包：隐私屏（独立大按钮）、自动录屏/截图超 4 路、
  // 远控会话里的聊天文字按钮。
  // 与屏幕墙档位同一套体系：服务端没明确下发 true 就当没买；
  // 价格只在商城/套餐里体现，客户端永远不显示金额。
  'privacy',
  'record',
  'chat',
};

bool licenseFeature(String key) {
  final cfg = LicenseClient.instance.savedConfigMap;
  final f = cfg['features'];
  if (f is Map) {
    if (f.containsKey(key)) return f[key] == true;
    return !kPaidFeatures.contains(key);
  }
  return !kPaidFeatures.contains(key);
}

/// 品牌图标（48×48 PNG 内嵌）。首页标题栏、激活页、连接区共用这一份，
/// 调用方不需要处理资源缺失。
/// 构建产物里 assets/icon.png 并不在 flutter 的资源清单里（清单只有 icon.svg），
/// 真机上 Image.asset 会直接抛资源缺失、退化成蓝色方块，所以这里走内存解码。
const _kBrandLogoB64 =
    'iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAYAAABXAvmHAAAAIGNIUk0AAHomAACAhAAA+gAAAIDoAAB1MAAA6mAAADqYAAAXcJy6UTwAAAAGYktHRAD/AP8A/6C9p5MAAAAHdElNRQfqCwcJNA7CT36TAAAAJXRFWHRkYXRlOmNyZWF0ZQAyMDI2LTExLTA3VDA5OjQxOjMyKzAwOjAw8I97hwAAACV0RVh0ZGF0ZTptb2RpZnkAMjAyNi0xMS0wN1QwOTo0MTozMiswMDowMIHSwzsAAAAodEVYdGRhdGU6dGltZXN0YW1wADIwMjYtMTEtMDdUMDk6NTI6MTQrMDA6MDDdi7RgAAAHRUlEQVRo3u2ZbWxbVxnHf+fce/1y7SR20rRpkrasXdY26dKSTgyJUjbUbUhUGkhjXwrqpo5KA1ViWgX9MCHUapvEFxAa/cBQBaNo2iYN+DBG1W1oVOlo6egbNJ3aJfSNrHl1Yju2r+89hw/OEjvOi+14LR/6lyzL9/g+5/mf53n+5zn3wh3cwaIg5hx5dRjcyWEpQYgSTVYRWoPnwcZ6eO80PNNVIoHDwxCIQnoMdkTgtaQNQt4GBopwKEUsphECtIJv1y9A4OAAREOQTYE01qHVLrTeBFi3ngAecAFpHMLNnsbyQToNu5qm/mAW3dLkhwkHpFyPcl9Bqftug+P5+Cpab8M0d6LVSZYvLRgsTou4A8E6gVK7/w+cz0GrdSi1BwyLoZEFCAgBE7EQWneVav/WkNCdCBVBGgWXi1NIaBBKgvZVPtmMb8F8elcaBCZCGjPtmJVZmx/LbUlHxCRi5Wb754hLb8KrjnFd+LP6BDTsWRfk2Q4bKQSGgIMXJ9hzMjFz7sIIVYiqa7vfgHujJj5DYE7ufxsiBqGZS6XhnlqDTfXmorKr6gTClqA1VFhorSGDqCVB5RxHw+YGk1e/Ustb2+p4pj1I0KiMRsUpJMn5g2Y6BTS015m02IXr0hoyeG6jzdH+LKeGstRakl9+sYauhtze+OLmMDWm4PnzE7i6DCcqJVBnCX60wWYsq3nl4zT9SUUkINi5JsDTa4M0BgoJ+A3B7rU2T7ZpriQUGk1b7fTUPiloDYqKUqlsAoaAvR02+zpDAHxzpZ/X+9JsbfKxfYUPY56mz5KCu2uNousXR7P8rCdFVlF2QZdHQMPDLT6+vz44Nc/9jRb3Nxa3SZ6G0Ywi7UHAgIhPYs5ScSlX8fzZBBfGVEVqVBYBKWB7q4+ob+7az3iad/sdXu/LcHbUJeFqQqZgQ8TgsVV+Hm7xY5vTnmrA1ZXrUFkEFPBST4rlQcmjKwPIGfPGHMX+M0l+fSlN3NEFK3p22OXNqxkeW+nnQFeYVeFcKtmmZF9niONDLlcTeVEokVPZMtoz5rHreJyXLiTx8hQj42kOnEny854UcVfnLIu8j4SUB7/rzfC9v8fpn1BT93Y2WDzVFuCeOoN1dQarawysEj0rfx8QMJrWvD/g4ulpBkduOPzqUpoFVVDAn687HLw4UbAR790Q4q9fi/LeI1GOPBRhyxKLhY1VupEJ+NJSC99kDjlKc7g3TcIpXcTfuJLhWl5/FDQFzbZkuS25u9agI2J8RgR0rpjX1EzL4c2U4vSIW7qKCLiaVPSMzd3gRXyiJHtlq1CzLfnyUot7o9O3xhzN+IyiXQiO0ow6atYxT2kSJW7JJRNY4pc812nzSIuP1WEDX17v4pfkii6/rVgAhqCg/1Eazgw7HLuZ5cRglnc+yVYxAhqagpIdawIs8RdnXWNQsiIkuTGhSjKHhnqfLEjDgZTH7u5xPhydtFFtGY05ipH07A5GfZKHmss7wG1ZZhW0Ff8ezfJRXJV9eiuNgIChtObiZNEpTcEeAPCdNUHaS1EODY0BwdNrgwTyUujtaxkS2TJb0ZIJAGmlOXAuyXe7x3ny2BhPHBvj5GB2aryt1uCFrjDNtpybhIYaS/DjjSEeaCqM2JYmP6trS5POfJSlQqeGXE4NulPejGQ0h7fWEp2si0dX+gmZghfPJ/lg0CXl6qnCNiV01pvs7bD51l3Fbcg3PhegOWTww1MJ3h/IluxTed1oQX4K/tLv8MK5JPu7wlOKsq3Zx+YGk+6BnJoMZTQRn2BjvcnWZRbNtjGn+S80WjzV5qd7MFvywWZRh3ql4Mh/HX7QoWjJcyzql2xf4Wf7Cv+899+c8KjxyanudNxRvNGXwS3jXLCoM7HfgD3r7QLnS4GrNH/4T4rt78TY3T3O+ZEsWmte/miCt/tL0/9PUXkENHy91c+O1YGCy7GMx2hG02QbBM1iT2IZxU9Ox/nNxxnGsnBqxOPEcJYHl1n86ZpT9qlskc+FNBOunkqBuKN49mScdz9xaY8YrAoZPH5XgAeXTyvO9aTL7/tyzn/q6OVxxeXxTEVP8ConIOCPVx0y3jj7Px+ivc7kp+cS/LbXwdNwJalAOWQUPNDkm3o/ojUIRO4RZp6tSrG4Igbeuu5wIeayKWpytN/By3dICi7FPZKeJjwZJTEZuWph8Y8WBfQlFH0JZ9aV7I17dN90aA5KbqYUR29kiLvlT/PZEZgkMdf1/pRix9/GkQISriZVpWe8cxPQgJAe6FQ1Qq2B4TJOavMYyqBU0RZdvA9oDYOXkwhxvLprtUgIcQJhxvAKQzgLAQmNbSCNl5HG0cW/magCpPwAKX+Bdj1qIgVDxSkkLZAuKHEFw3wC4T2ee90kbsNbSu0hxL+Qxmsor4+LKWgZKPjH7Mt7aAhsK9f0Zx2obZAo79aHQkrN+JDC9EM4C2MG7GwogQDAoX+AfR84Q9y2NBLkFrElBR/Ww77w7fHjDubB/wDVl6DcuQ5aOwAAAABJRU5ErkJggg==';

Widget brandLogo(double size) {
  try {
    return Image.memory(
      base64Decode(_kBrandLogoB64),
      width: size,
      height: size,
      filterQuality: FilterQuality.high,
      gaplessPlayback: true,
    );
  } catch (_) {
    return Container(
      width: size,
      height: size,
      color: const Color(0xFF1B72D6),
    );
  }
}

/// 被控端免授权上报通道（定制版，2026-11-14 v2）。
///
/// 被控端不激活授权码：每 60s 向地址簿服务上报 {分组码, 机器指纹, 识别码}，
/// 服务端据此登记设备与在线状态；管理端拉取清单时按分组码看到这些设备。
/// 授权卡只管管理端的控制权——卡到期被控端上报无感、永不提示，管理端
/// 续费后立即恢复可见可控。
/// 远程指令（运行程序 / 卸载）在 /api/report 响应里带回，回执走
/// /api/cmd_ack（分组码 + 机器指纹，无需 token）。
///
/// v3（2026-11-14）：套餐配置下发同步。每次轮询先从构建期基址拉
/// /api/agent_config（与 hdlic /api/verify 下发给管理端的 config 同源），
/// 把打洞服务器 / 密钥 / 地址簿基址写进 RustDesk 配置——后台改套餐配置，
/// 被控端 60s 内跟上，与手动激活的管理端完全一致，无需重新出包。
/// 配置源固定用构建期基址（稳定），上报目标跟随配置里的 api_server。
///
/// v4（2026-11-14）：分组码可配置。安装包通用——装机时带
/// RuntimeAroker_Setup.exe /S /CODE=HDxxx 即归到该客户码下；已部署设备
/// 由后台「换码下发」（hdlic card_push）经 /api/report 响应的 reassign
/// 字段实时切换，被控端持久化新码。各码设备严格分组，互不可见。
class AgentReporter {
  AgentReporter._();

  static final AgentReporter instance = AgentReporter._();

  Timer? _timer;
  String _code = '';
  String _cfgBase = ''; // 配置下发源：构建期基址，恒定不变
  String _base = ''; // 上报 / 回执目标：跟随套餐 api_server
  String? _lastCfgRaw;
  bool _started = false;
  int _ticks = 0; // 轮询计数：配置同步每 4 轮一次（≈60s），上报每轮（15s）

  /// 启动 60s 上报（识别码就绪后调用）。重复调用会重置定时器。
  ///
  /// v4（2026-11-14）：分组码三来源按优先级解析，安装包无需按客户重出：
  ///  1. 后台「换码下发」保存的码（reassign 持久化，最高优先级）
  ///  2. 安装期 /CODE= 参数写入的注册表（HKCU\Software\<进程名> GroupCode）
  ///  3. 构建期嵌入的默认码（兜底）
  /// 全部为空则不上报。同一个安装包：给不同客户装机带不同 /CODE= 即可，
  /// 各码设备在后台按 (code, machine_id) 严格分组，互不可见。
  ///
  /// v4.1（2026-11-14）：心跳 60s -> 15s（用户要求新设备上线 10~15 秒可见；
  /// 换码下发切换同步提速到 ≤15 秒）。套餐配置同步仍按 60s 节流（每 4 轮）。
  Future<void> start(String defaultCode, String base) async {
    if (_started) return;
    if (base.isEmpty || base.startsWith('__')) return;
    _started = true;
    _cfgBase = base;
    _base = base;
    // 2026-12-13：先把安装期固化的服务器配置写进 RustDesk option，
    // 保证首启即用正确中继（即使首轮 /api/agent_config 拉取失败）。
    await _applyInstallConfig();
    _code = await _resolveCode(defaultCode);
    if (_code.isEmpty) return; // 没有任何可用分组码：静默不上报
    _timer?.cancel();
    _poll();
    _timer = Timer.periodic(
        const Duration(seconds: 15), (_) => _poll());
  }

  /// 分组码解析：本地保存（后台下发）> 注册表（安装参数）> 构建期默认。
  Future<String> _resolveCode(String defaultCode) async {
    try {
      final saved = LicenseClient.instance.agentGroupCode.trim();
      if (saved.isNotEmpty) return saved;
      final reg = await _registryGroupCode();
      if (reg.isNotEmpty) return reg;
    } catch (_) {}
    return defaultCode.trim();
  }

  /// 安装期 /CODE= 写入的注册表分组码：
  /// HKCU\Software\<进程名（去 .exe）>\GroupCode。进程名自动跟随品牌名。
  Future<String> _registryGroupCode() async {
    if (!Platform.isWindows) return '';
    try {
      var exe = Platform.resolvedExecutable.replaceAll('\\', '/');
      exe = exe.split('/').last;
      if (exe.toLowerCase().endsWith('.exe')) {
        exe = exe.substring(0, exe.length - 4);
      }
      if (exe.isEmpty) return '';
      final r = await Process.run('reg',
          ['query', 'HKCU\\Software\\$exe', '/v', 'GroupCode'])
          .timeout(const Duration(seconds: 4));
      final out = (r.stdout ?? '').toString();
      final m =
          RegExp('GroupCode\\s+REG_SZ\\s+([^\\r\\n]+)').firstMatch(out);
      return (m?.group(1) ?? '').trim();
    } catch (_) {
      return '';
    }
  }

  /// 安装期固化配置（2026-12-13）：读 NSIS 安装脚本写入的注册表值，
  /// HKCU\Software\<进程名>\ 下 RendezvousServer / RelayServer / ServerKey / ApiServer。
  /// 首启即在 /api/agent_config 拉取前应用，避免错配窗口期。
  Future<void> _applyInstallConfig() async {
    if (!Platform.isWindows) return;
    try {
      var exe = Platform.resolvedExecutable.replaceAll('\\', '/');
      exe = exe.split('/').last;
      if (exe.toLowerCase().endsWith('.exe')) {
        exe = exe.substring(0, exe.length - 4);
      }
      if (exe.isEmpty) return;
      final r = await Process.run('reg',
          ['query', 'HKCU\\Software\\$exe'])
          .timeout(const Duration(seconds: 4));
      final out = (r.stdout ?? '').toString();
      String val(String name) {
        final m = RegExp('$name\\s+REG_SZ\\s+([^\\r\\n]+)').firstMatch(out);
        return (m?.group(1) ?? '').trim();
      }

      final cfg = <String, dynamic>{};
      final rv = val('RendezvousServer');
      final relay = val('RelayServer');
      final key = val('ServerKey');
      final api = val('ApiServer');
      if (rv.isNotEmpty) cfg['rendezvous_server'] = rv;
      if (relay.isNotEmpty) cfg['relay_server'] = relay;
      if (key.isNotEmpty) cfg['key'] = key;
      if (api.isNotEmpty) cfg['api_server'] = api;
      if (cfg.isNotEmpty) await LicenseClient.instance.applyConfig(cfg);
    } catch (_) {
      // 注册表不可读：用首轮 /api/agent_config 拉取兜底，不阻断启动
    }
  }

  void stop() {
    _timer?.cancel();
    _timer = null;
    _started = false;
  }

  /// 套餐配置同步（不依赖识别码）：与激活型客户端 /api/verify 的 config
  /// 同源。网络参数经 applyConfig 写进 RustDesk 配置（优先级高于编译期
  /// 写死的地址，重启客户端后生效），地址簿基址跟随 api_server。
  Future<void> _syncConfig(LicenseClient lc) async {
    Map<String, dynamic> data;
    try {
      final res = await http
          .post(Uri.parse('$_cfgBase/api/agent_config'),
              headers: const {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
              },
              body: jsonEncode({'code': _code}))
          .timeout(const Duration(seconds: 12));
      if (res.statusCode != 200) return;
      data = jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
    } catch (_) {
      return; // 断网：静默，下轮重试
    }
    final cfg = data['config'];
    if (data['ok'] != true || cfg is! Map) return;
    final api = (cfg['api_server'] ?? '').toString().trim();
    if (api.isNotEmpty && api != _base && !api.startsWith('__')) {
      _base = api; // 上报目标跟随套餐下发（构建期基址只是首启兜底）
    }
    final raw = jsonEncode(cfg);
    if (raw == _lastCfgRaw) return; // 配置没变不重复写
    _lastCfgRaw = raw;
    await lc.applyConfig(Map<String, dynamic>.from(cfg));
  }

  Future<void> _poll() async {
    final lc = LicenseClient.instance;
    // v4.1：上报 15s 一轮；配置同步每 4 轮一次（≈60s），避免打套餐配置接口
    _ticks++;
    if (_ticks == 1 || _ticks % 4 == 1) {
      await _syncConfig(lc);
    }
    var peer = '';
    try {
      peer = gFFI.serverModel.serverId.text.trim();
    } catch (_) {}
    if (peer.isEmpty) return; // 识别码未就绪，下轮再报
    final mid = await lc.machineId();
    if (mid.isEmpty) return;
    Map<String, dynamic> data;
    try {
      final res = await http
          .post(Uri.parse('$_base/api/report'),
              headers: const {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
              },
              body: jsonEncode({
                'code': _code,
                'machine_id': mid,
                'peer_id': peer,
                'name': peer,
              }))
          .timeout(const Duration(seconds: 12));
      if (res.statusCode != 200) return;
      data = jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
    } catch (_) {
      return; // 断网：静默，下轮重试
    }
    if (data['ok'] == true) {
      // 后台「换码下发」：响应携带 reassign = 新分组码。持久化保存
      // （重启后仍生效）并立即以新码重新上报，60s 内完成整组设备切换。
      final re = (data['reassign'] ?? '').toString().trim();
      if (re.isNotEmpty && re != _code) {
        try {
          await LicenseClient.instance.setAgentGroupCode(re);
        } catch (_) {}
        _code = re;
        _poll();
        return;
      }
      final cmds = data['cmds'];
      if (cmds is List && cmds.isNotEmpty) {
        await lc.handleCommands(cmds, _ack);
      }
    }
  }

  Future<void> _ack(dynamic id, bool ok, String result) async {
    final mid = await LicenseClient.instance.machineId();
    try {
      await http
          .post(Uri.parse('$_base/api/cmd_ack'),
              headers: const {
                'Content-Type': 'application/json',
                'Accept': 'application/json'
              },
              body: jsonEncode({
                'code': _code,
                'machine_id': mid,
                'id': id,
                'ok': ok,
                'result': result,
              }))
          .timeout(const Duration(seconds: 12));
    } catch (_) {}
  }
}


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
