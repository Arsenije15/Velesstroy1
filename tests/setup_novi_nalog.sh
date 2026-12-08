#!/bin/bash
# Priprema test okruženja na novom nalogu / u novom razgovoru (08.12.2026).
# Pre toga: zip sa test fajlovima raspakovan u /home/claude/fixtures (folder velesstroy_fixtures/).
# Pokretanje iz repoa:  bash tests/setup_novi_nalog.sh
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd); F=/home/claude/fixtures/velesstroy_fixtures
mkdir -p /home/claude/pbtest /home/claude/bk/ydisk /home/claude/work/spec /home/claude/arsenije15 /tmp/dl /tmp/apkb/tools
cp -r $F/pbtest/. /home/claude/pbtest/ && cp $REPO/tests/* /home/claude/pbtest/
cp $F/uploads/* /mnt/user-data/uploads/                       # stari prefiksi koje testovi traže
[ -d $F/work ] && cp -r $F/work/. /home/claude/work/            # photo.jpg (zamena) i spec/spec.xlsx
ln -sfn /home/claude/vs_snap /home/claude/arsenije15/velesstroy1   # stara putanja repoa u testovima
cd /home/claude/pbtest && [ -x pocketbase ] || { curl -fsSLo pb.zip https://github.com/pocketbase/pocketbase/releases/download/v0.39.10/pocketbase_0.39.10_linux_amd64.zip && unzip -o -q pb.zip pocketbase && chmod +x pocketbase; }
cd /home/claude/bk && [ -x rclone ] || { curl -fsSLo rc.zip https://github.com/rclone/rclone/releases/download/v1.68.2/rclone-v1.68.2-linux-amd64.zip && unzip -o -q rc.zip && cp rclone-v1.68.2-linux-amd64/rclone .; }
cp /home/claude/bk/rclone /usr/local/bin/rclone
[ -f /tmp/dl/bundletool.jar ] || curl -fsSLo /tmp/dl/bundletool.jar https://github.com/google/bundletool/releases/download/1.17.2/bundletool-all-1.17.2.jar
cd /tmp/apkb/tools && unzip -o -q /tmp/dl/bundletool.jar linux/aapt2 && chmod +x linux/aapt2
cat > Verify.java <<'J'
import com.android.apksig.ApkVerifier; import java.io.File;
public class Verify { public static void main(String[] a) throws Exception {
 ApkVerifier.Result r = new ApkVerifier.Builder(new File(a[0])).build().verify();
 System.out.println("verified="+r.isVerified()+" v1="+r.isVerifiedUsingV1Scheme()+" v2="+r.isVerifiedUsingV2Scheme()+" v3="+r.isVerifiedUsingV3Scheme());
 for (Object e: r.getErrors()) System.out.println("ERR "+e); } }
J
javac -cp /tmp/dl/bundletool.jar Verify.java
pip install -q --break-system-packages playwright openpyxl requests "moto[server]" opencv-python-headless pdfplumber
pip uninstall -y -q --break-system-packages xlrd 2>/dev/null || true   # na serveru nema xlrd (ui1978)
python3 -m playwright install --with-deps chromium >/dev/null
echo "Spremno. Lanac: cd /home/claude/pbtest && rm -rf /home/claude/vs_snap && cp -r $REPO /home/claude/vs_snap && rm -rf chain.out backup_state o_*.txt && R=/home/claude/vs_snap bash chain.sh; python3 chk_chain.py"
