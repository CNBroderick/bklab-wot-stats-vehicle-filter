# -*- coding: utf-8 -*-
import hashlib
import json
import os
import re
import time
import xml.etree.ElementTree as ET
import zipfile

WBP_ID = 'C442DC405535427FB60136889E4165F2'
MOD_ID = 'bklab.wot.vehicle.filter'
VERSION = ET.parse('meta.xml').findtext('version')
if not re.match(r'^\d+\.\d+\.\d+\Z', VERSION) or ET.parse('meta.xml').findtext('id') != MOD_ID:
    raise ValueError('Invalid meta.xml')
OUT = 'dist/%s_%s.wotmod' % (MOD_ID, VERSION)
BASE = 'https://wot-cdn.ly.run/plugin/vehicle-filter/'


def artifact(path):
    name = os.path.basename(path)
    with open(path, 'rb') as f:
        data = f.read()
    return dict(fileName=name, size=len(data), sha256=hashlib.sha256(data).hexdigest(),
                downloadUrl=BASE + name)


def write_entry(out, name, data):
    info = zipfile.ZipInfo(name)
    info.compress_type = out.compression
    out.writestr(info, data)


def package(game):
    version = ET.parse(os.path.join(game, 'version.xml')).findtext('version')
    client = re.search(r'\b(\d+(?:\.\d+){3})\b', version).group(1)
    mod = os.path.basename(OUT)
    path = OUT[:-7] + '_' + client + '.wbp'
    xml = u"""<?xml version="1.0" encoding="gb2312"?>
<Package>
  <ID>{0}</ID>
  <Name>履迹坦克收益筛选 v{1}</Name>
  <Version>{2}</Version>
  <Author>Broderick</Author>
  <Url><![CDATA[https://wot.ly.run/vehicle-filter]]></Url>
  <Summary><![CDATA[在车库坦克筛选的特殊分类中，按银币加成、经验加成和战争债券收益筛选坦克。支持多选，独立使用，无需战绩助手。安装前请移走旧版筛选插件。
更新网址：https://wot.ly.run/vehicle-filter
源码网址：https://github.com/CNBroderick/bklab-wot-stats-vehicle-filter]]></Summary>
  <EscapePath><File Name="mods\\{2}\\{3}"/></EscapePath>
  <KeepPath></KeepPath>
  <FileList></FileList>
</Package>
""".format(WBP_ID, VERSION, client, mod)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as out:
        with open(OUT,'rb') as f:
            write_entry(out,'Files/'+mod,f.read())
        with open('wbpimg.jpg','rb') as f:
            write_entry(out,'wbpimg.jpg',f.read())
        write_entry(out,'wbpinfo',xml.replace('\n','\r\n').encode('gb2312'))
    manifest = artifact(OUT)
    manifest.update(version=VERSION,wotVersion=client,wbp=artifact(path),
                    builtAt=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(os.path.getmtime(OUT))),
                    repoUrl='https://github.com/CNBroderick/bklab-wot-stats-vehicle-filter')
    with open('dist/latest.json','wb') as f:
        json.dump(manifest,f,indent=2,sort_keys=True)
    print(path)
