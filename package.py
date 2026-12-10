#!/usr/bin/env python3
"""
package.py - build.py 결과(dist/fonts)로 GitHub Release용 파일을 만든다.

    python package.py [--fonts dist/fonts] [--out release/<yyMMddE>]

  Pretender-<버전>.zip, PretenderSL-…, PretenderTF-…, PretenderSLTF-…  패밀리별 10종 + OFL.txt
  Pretender-All-<버전>.zip                                            40종 + OFL.txt
  Pretender.mobileconfig 등 4개                                        iOS 설치 프로파일 (각 10종)
"""

import argparse
import datetime
import glob
import os
import plistlib
import uuid
import zipfile

from build import RELEASE

HERE = os.path.dirname(os.path.abspath(__file__))
WEEKDAYS = "月火水木金土日"


def release_folder(release=RELEASE):
    """2026.11.17 -> 261117火 (yyMMddE, 일본어 로케일 요일)"""
    d = datetime.datetime.strptime(release, "%Y.%m.%d").date()
    return d.strftime("%y%m%d") + WEEKDAYS[d.weekday()]

# (출력 폴더, zip/프로파일 이름, PayloadIdentifier, PayloadUUID)
# 식별자·UUID를 고정해 두면 새 프로파일을 설치할 때 이전 것이 교체된다.
PACKAGES = [
    ("Pretender", "Pretender", "com.local.fonts.pretender", "2966E7E9-7ACC-4261-8708-1EA8D3C4F5B8"),
    ("PretenderSL", "PretenderSL", "com.local.fonts.pretendersl", "7B21E539-859D-4B33-BC19-1D021B50C7A9"),
    ("Pretender TF", "PretenderTF", "com.local.fonts.pretendertf", "AE14FE99-A697-4129-8A5E-87CB2927E082"),
    ("PretenderSL TF", "PretenderSLTF", "com.local.fonts.pretendersltf", "9CDE8D7B-53D8-46A4-BA11-F395E76E3BE2"),
]
NOTICE = ("Copyright (c) 2021, Kil Hyung-jin (https://github.com/orioncactus/pretendard), "
          "with Reserved Font Name Pretendard. Licensed under the SIL Open Font License, Version 1.1 "
          "(https://openfontlicense.org). Pretender is an unofficial derivative of Pretendard.")


def profile(folder, ident, top_uuid, fonts):
    names = [os.path.basename(p)[:-4] for p in fonts]
    payloads = [{
        "Font": open(p, "rb").read(),
        "Name": os.path.basename(p),
        "PayloadDisplayName": n,
        "PayloadIdentifier": f"{ident}.{n}",
        "PayloadType": "com.apple.font",
        "PayloadUUID": str(uuid.uuid5(uuid.UUID(top_uuid), n)).upper(),
        "PayloadVersion": 1,
    } for p, n in zip(fonts, names)]
    return {
        "PayloadContent": payloads,
        "PayloadDescription": f"{len(names)}개 폰트: {', '.join(names)}\n\n{NOTICE}",
        "PayloadDisplayName": folder,
        "PayloadIdentifier": ident,
        "PayloadRemovalDisallowed": False,
        "PayloadType": "Configuration",
        "PayloadUUID": top_uuid,
        "PayloadVersion": 1,
    }


def zip_fonts(path, entries):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for src, arc in entries:
            z.write(src, arc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", default=os.path.join("dist", "fonts"))
    ap.add_argument("--out", default=os.path.join(HERE, "release", release_folder()))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    ofl = os.path.join(HERE, "OFL.txt")

    everything = []
    for folder, stem, ident, top_uuid in PACKAGES:
        fonts = sorted(glob.glob(os.path.join(args.fonts, folder, "*.ttf")))
        if len(fonts) != 10:
            raise SystemExit(f"{folder}: 폰트 {len(fonts)}개 (10개여야 함) - build.py를 먼저 실행")
        entries = [(p, f"{stem}/{os.path.basename(p)}") for p in fonts]
        everything += entries
        zip_fonts(os.path.join(args.out, f"{stem}-{RELEASE}.zip"), entries + [(ofl, f"{stem}/OFL.txt")])
        with open(os.path.join(args.out, f"{stem}.mobileconfig"), "wb") as fp:
            plistlib.dump(profile(folder, ident, top_uuid, fonts), fp)
    zip_fonts(os.path.join(args.out, f"Pretender-All-{RELEASE}.zip"), everything + [(ofl, "OFL.txt")])

    for p in sorted(os.listdir(args.out)):
        print(f"{os.path.getsize(os.path.join(args.out, p)) / 1e6:6.1f} MB  {p}")


if __name__ == "__main__":
    main()
