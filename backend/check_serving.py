# -*- coding: utf-8 -*-
"""生产托管验证脚本（临时）。"""
import re
import urllib.request

for p in ['/', '/login', '/api/health']:
    r = urllib.request.urlopen('http://127.0.0.1:5001' + p, timeout=15)
    body = r.read().decode('utf-8', 'replace')
    kind = 'JSON' if body.strip().startswith('{') else ('HTML' if '<div id=' in body else '其他')
    print(f'{p:12s} -> {r.status} {kind}')

idx = urllib.request.urlopen('http://127.0.0.1:5001/', timeout=15).read().decode()
assets = re.findall(r'/assets/[^"]+', idx)
r2 = urllib.request.urlopen('http://127.0.0.1:5001' + assets[0], timeout=15)
print(f'{assets[0]} -> {r2.status} JS 长度 {len(r2.read())}')
