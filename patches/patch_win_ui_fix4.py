"""Windows 管理端标签栏样式对齐（2027-01-02）：
「最近 / 收藏 / 地址簿」选中态由蓝色改为青绿色，下划线贴合图标+文字宽度。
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

    old = """        child: Container(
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
        ),"""
    new = """        child: Container(
          height: 44,
          padding: const EdgeInsets.symmetric(horizontal: 10),
          child: Container(
            decoration: BoxDecoration(
              border: Border(
                bottom: BorderSide(
                  color: active ? _C.teal : Colors.transparent,
                  width: 2,
                ),
              ),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(icon, size: 16, color: active ? _C.teal : _C.sub),
                const SizedBox(width: 6),
                Text(label,
                    style: TextStyle(
                        fontSize: 12.5,
                        fontWeight: FontWeight.w600,
                        color: active ? _C.teal : _C.sub)),
              ],
            ),
          ),
        ),"""
    src, n = apply(src, old, new, 'tab.tealActiveAndTightUnderline')
    if src != orig:
        open(path, 'w', encoding='utf-8', newline='\n').write(src)
    print(path, 'applied', n, 'anchors')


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
        print('=== patch fix4 UI dir:', d)
        patch(os.path.join(d, 'client_home_page.dart'))
    print('WIN_UI_FIX4_OK')


if __name__ == '__main__':
    main()
