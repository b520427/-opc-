import hashlib
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
main = root/'app/src/main'
source = root.parent/'见作-手机交互预览.html'
sdk = Path(os.environ.get('ANDROID_SDK_ROOT') or os.environ.get('ANDROID_HOME') or 'E:/android-sdk')
jdk = Path(os.environ.get('JIANZ_JDK') or 'E:/Java')
platform = sdk/'platforms/android-34/android.jar'
tools = sdk/'build-tools/34.0.0'
exe = '.exe' if os.name=='nt' else ''

def run(*args,capture=False):
    result=subprocess.run([str(x) for x in args],check=True,stdout=subprocess.PIPE if capture else None)
    return result.stdout.decode('utf-8','replace') if capture else ''

def build():
    if not source.is_file() or not platform.is_file() or not (jdk/'bin'/('javac'+exe)).is_file():
        raise SystemExit('请先构建网页并配置 Android SDK 34、Build Tools 34.0.0 及 JIANZ_JDK。')
    data=source.read_bytes()
    if b'jianzBack' not in data or b'data:image/webp;base64,' not in data:
        raise SystemExit('只打包包含完整封面和原生返回入口的新版网页。')
    java=jdk/'bin'/('java'+exe); signer=tools/'lib/apksigner.jar'; aapt2=tools/('aapt2'+exe)
    keydir=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.local/share')/'JianzPreview'
    keydir.mkdir(exist_ok=True,parents=True); key=keydir/'preview-debug.jks'
    if not key.exists():
        run(jdk/'bin'/('keytool'+exe),'-genkeypair','-keystore',key,'-storetype','JKS','-storepass','android','-keypass','android','-alias','androiddebugkey','-keyalg','RSA','-keysize','2048','-validity','3650','-dname','CN=Jianz Local Preview, O=Local Development, C=CN','-noprompt')
    with tempfile.TemporaryDirectory(prefix='jianz-apk-') as tmp:
        d=Path(tmp); assets=d/'assets';classes=d/'classes';dex=d/'dex';
        for p in (assets,classes,dex):p.mkdir()
        (assets/'index.html').write_bytes(data)
        # Windows aapt2 needs ASCII staging paths even when the workspace name is Unicode.
        staged = Path(shutil.copytree(main, d/'appsrc'))
        run(aapt2,'compile','--dir',staged/'res','-o',d/'res.zip')
        run(aapt2,'link','-o',d/'unsigned.apk','--manifest',staged/'AndroidManifest.xml','-I',platform,'-A',assets,d/'res.zip')
        run(jdk/'bin'/('javac'+exe),'--release','8','-encoding','UTF-8','-classpath',platform,'-d',classes,*sorted((staged/'java').rglob('*.java')))
        with zipfile.ZipFile(d/'app.jar','w',zipfile.ZIP_DEFLATED) as jar:
            for c in classes.rglob('*.class'):jar.write(c,c.relative_to(classes).as_posix())
        run(java,'-cp',tools/'lib/d8.jar','com.android.tools.r8.D8','--min-api','26','--lib',platform,'--output',dex,d/'app.jar')
        with zipfile.ZipFile(d/'unsigned.apk','a') as package:package.write(dex/'classes.dex','classes.dex')
        run(tools/('zipalign'+exe),'-f','4',d/'unsigned.apk',d/'aligned.apk')
        run(java,'-jar',signer,'sign','--ks',key,'--ks-key-alias','androiddebugkey','--ks-pass','pass:android','--key-pass','pass:android','--v4-signing-enabled','false','--out',d/'verified.apk',d/'aligned.apk')
        run(java,'-jar',signer,'verify','--verbose',d/'verified.apk')
        run(tools/('zipalign'+exe),'-c','4',d/'verified.apk')
        info=run(tools/('aapt'+exe),'dump','badging',d/'verified.apk',capture=True)
        assert "package: name='campus.jianz.preview'" in info and "launchable-activity: name='campus.jianz.preview.MainActivity'" in info
        assert "application: label='灵感星球' icon='res/drawable/mark.xml'" in info,info
        assert "sdkVersion:'26'" in info and "targetSdkVersion:'34'" in info,info
        perms=run(tools/('aapt'+exe),'dump','permissions',d/'verified.apk',capture=True)
        assert 'uses-permission' not in perms,perms
        with zipfile.ZipFile(d/'verified.apk') as package:
            assert package.read('assets/index.html')==data and package.testzip() is None
        target=root/'out'/'见作-安卓预览.apk';target.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent,delete=False,suffix='.tmp') as handle:handle.write((d/'verified.apk').read_bytes())
        os.replace(handle.name,target)
        print('Verified package: campus.jianz.preview, minimum API 26, no requested permissions')
        print('Embedded page SHA256:',hashlib.sha256(data).hexdigest());print('APK:',target,target.stat().st_size)

if __name__=='__main__':build()
