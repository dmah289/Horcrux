#!/usr/bin/env bash
# Chạy một script C# trong Play qua Unity CLI rồi trả file kết quả. Mọi phép đo cần Play (trace, số đo, ảnh chụp) đi qua đây.
# Editor phải đang mở project. Chạy từ gốc project hoặc đặt PROJECT_PATH; UNITY_CLI ép đường dẫn unity.exe (mặc định tìm `unity` trên PATH).
# PLAY_FROM_BUILD_SCENE=1 vào Play từ scene đầu của Build Settings (PlayFrom.Arm), không cần mở scene khởi động trước.
# SIZES="1080x2340 1080x1920" chạy một lần mỗi cỡ Game view, file ra thêm hậu tố _<cỡ>, __SIZE__ trong script thành cỡ đó; xong trả cỡ cũ.
# DEVICES="Poco M7 Pro 5G;iOS Notch Device" chạy một lần mỗi máy trên Device Simulator (tên cách nhau bằng ;), hậu tố và __SIZE__
#   là tên máy đã thay khoảng trắng bằng _; xong trả view Play về như cũ. Có cả SIZES thì chạy SIZES trước.
# Dùng: bash playrun.sh <script .cs> <file ra> [marker] [token] [timeout giây]
#   marker  chuỗi trong script được thay bằng đường dẫn file ra kiểu Windows, đúng một lần (mặc định __OUT__)
#   token   chuỗi script trả về ở dòng cuối, để biết eval đã chạy tới cuối (mặc định playrun)
# VARS="LANG=vi;LEVEL=12" thay __LANG__, __LEVEL__ trong script, cách nhau bằng ;. Script không có chỗ đó, hay còn __TÊN__ chưa
#   có giá trị, thì dừng trước khi vào Play.
# KEEP_SAVE=1 giữ PlayerPrefs lượt chạy để lại; mặc định chụp trước Play và trả sau khi thoát Play (PrefsSnapshot).
# --cmd <lệnh…> thay cho script và file ra: vào Play, chờ tới khi đang Play thật, chạy lệnh shell đó, thoát Play; mã thoát là của lệnh.
#   Cho kịch bản đo của dự án tự gọi CLI nhiều lượt trong một phiên Play. Không dùng cùng SIZES, DEVICES, VARS.
# In đường dẫn và cỡ file, phần kết quả trước LOG (tối đa 4 KB, trace thì bỏ), LOG đã bỏ stack trace và gộp dòng lặp, rồi
# EXIT: lỗi console từ lúc script xong tới khi thoát Play hẳn (OnDestroy, dọn lúc thoát) — LOG không bắt được đoạn này.
set -u
# Bash đọc script dần trong lúc chạy: file bị sửa giữa lượt thì phần sau chạy lệch. Khối { … exit; } bắt đọc hết trước.
{
[ $# -ge 2 ] || { echo "dùng: playrun.sh <script .cs> <file ra> [marker] [token] [timeout giây] | --cmd <lệnh…>"; exit 2; }
CMD=()
if [ "$1" = "--cmd" ]; then
  shift; CMD=("$@")
  [ -z "${SIZES:-}${DEVICES:-}${VARS:-}" ] || { echo "--cmd không nhận SIZES, DEVICES, VARS"; exit 2; }
  set -- "" "$PWD/playrun_cmd"
fi
# unity.exe: UNITY_CLI, rồi `unity` trên PATH (bản MSIX ở WindowsApps), rồi đường cài cũ.
if [ -n "${UNITY_CLI:-}" ]; then U="$UNITY_CLI"
elif command -v unity >/dev/null 2>&1; then U="$(command -v unity)"
else U="/c/Users/$USERNAME/AppData/Local/Unity/bin/unity.exe"; fi
P="$(cygpath -w "${PROJECT_PATH:-$PWD}")"
SCRIPT="$1"; DEST="$2"; MARKER="${3:-__OUT__}"; TOKEN="${4:-playrun}"; TIMEOUT="${5:-240}"

# Chạy một file .cs trong Editor. com.unity.pipeline 1.0 bỏ `script eval_file`, thay bằng `script eval --file`: thử lệnh mới,
# chỉ khi Editor báo không nhận tham số (chưa chạy gì) mới gọi lệnh cũ.
evalfile() {
  local out code
  out="$("$U" cmd --project-path "$P" --result-only script eval --file "$(cygpath -w "$1")" 2>&1)"; code=$?  # unity-cli: ≥1.0
  if [ $code -ne 0 ] && echo "$out" | grep -qE 'INVALID_COMMAND_ARGS|no parameter --file'; then
    out="$("$U" cmd --project-path "$P" --result-only script eval_file --file "$(cygpath -w "$1")" 2>&1)"; code=$?  # unity-cli: bản cũ
  fi
  echo "$out"; return $code
}

# Bước đặt trạng thái trước Play (cỡ, máy, scene khởi động), đặt lại bao nhiêu lần cũng được: Editor bận quá giờ thì thử lại.
# Hỏng hẳn thì trả lỗi để bên gọi dừng: chạy tiếp là đo ở cỡ khác mà file ra vẫn mang tên cỡ được yêu cầu.
prepare() {
  local out code
  for i in 1 2 3; do
    out="$(evalfile "$1")"; code=$?
    [ $code -eq 0 ] && ! echo "$out" | grep -q '"success": false' && { echo "$out"; return 0; }
    echo "$out" | grep -qE 'EDITOR_TIMEOUT|504' || break
    waitready >/dev/null
  done
  echo "$out"; return 1
}

# DEVICES: một lần Play mỗi máy trên Simulator, gọi lại chính file này với PLAYRUN_DEVICE; xong trả view Play về như cũ.
if [ -n "${DEVICES:-}" ] && [ -z "${SIZES:-}" ]; then
  dir="$(dirname "$DEST")"; base="$(basename "$DEST")"
  case "$base" in *.*) name="${base%.*}"; ext=".${base##*.}" ;; *) name="$base"; ext="" ;; esac
  status=0
  IFS=';' read -ra devices <<< "$DEVICES"
  for d in "${devices[@]}"; do
    d="$(echo "$d" | sed 's/^ *//;s/ *$//')"; [ -n "$d" ] || continue
    slug="${d// /_}"
    echo "== $d"
    DEVICES= PLAYRUN_DEVICE="$d" PLAYRUN_SLUG="$slug" bash "$0" "$SCRIPT" "$dir/${name}_$slug$ext" "$MARKER" "$TOKEN" "$TIMEOUT" || status=1
  done
  restore="$(mktemp -d)"
  echo 'return Horcrux.Editor.Probe.SimulatorDevice.Restore();' > "$restore/restore.cs"
  echo "play view: $(evalfile "$restore/restore.cs" | head -c 200)"
  rm -rf "$restore"
  exit $status
fi

# SIZES: một lần Play mỗi cỡ, gọi lại chính file này với PLAYRUN_SIZE; xong trả Game view về cỡ trước lần đặt đầu.
if [ -n "${SIZES:-}" ]; then
  dir="$(dirname "$DEST")"; base="$(basename "$DEST")"
  case "$base" in *.*) name="${base%.*}"; ext=".${base##*.}" ;; *) name="$base"; ext="" ;; esac
  status=0
  for s in $SIZES; do
    echo "== $s"
    SIZES= DEVICES= PLAYRUN_SIZE="$s" bash "$0" "$SCRIPT" "$dir/${name}_$s$ext" "$MARKER" "$TOKEN" "$TIMEOUT" || status=1
  done
  restore="$(mktemp -d)"
  echo 'return Horcrux.Editor.Probe.GameViewSize.Restore();' > "$restore/restore.cs"
  echo "game view: $(evalfile "$restore/restore.cs" | head -c 200)"
  rm -rf "$restore"
  if [ -n "${DEVICES:-}" ]; then SIZES= bash "$0" "$@" || status=1; fi
  exit $status
fi
SIZE="${PLAYRUN_SIZE:-}"
DEVICE="${PLAYRUN_DEVICE:-}"
if [ -n "$SIZE" ]; then
  [[ "$SIZE" =~ ^([0-9]+)x([0-9]+)$ ]] || { echo "cỡ $SIZE phải dạng <rộng>x<cao>"; exit 2; }
  SIZE_W="${BASH_REMATCH[1]}"; SIZE_H="${BASH_REMATCH[2]}"
fi

WORK="$(mktemp -d)"
OUT="$WORK/out.txt"
[ ${#CMD[@]} -gt 0 ] || python -X utf8 -I -c '
import io, os, re, sys
script, out, dest, marker, size = sys.argv[1:6]
src = io.open(script, encoding="utf8").read()
if src.count(marker) != 1:
    sys.exit("%s phải chứa %s đúng một lần" % (script, marker))
src = src.replace("__SIZE__", size)
for pair in filter(None, (p.strip() for p in os.environ.get("VARS", "").split(";"))):
    name, sep, value = pair.partition("=")
    if not sep or "__%s__" % name not in src:
        sys.exit("VARS: %s không có chỗ __%s__ (viết TÊN=giá trị)" % (script, name))
    src = src.replace("__%s__" % name, value)
left = sorted(set(re.findall("__[A-Z][A-Z0-9_]*?__", src.replace(marker, ""))))
if left:
    sys.exit("%s còn %s chưa có giá trị, thêm vào VARS" % (script, ", ".join(left)))
io.open(dest, "w", encoding="utf8").write(src.replace(marker, out))
' "$SCRIPT" "$(cygpath -w "$OUT")" "$WORK/run.cs" "$MARKER" "${SIZE:-${PLAYRUN_SLUG:-}}" || exit 1

cli() { "$U" cmd --project-path "$P" "$@" >/dev/null 2>&1; }
ready() { "$U" status --project-path "$P" 2>&1 | grep -q "ready"; }
waitready() { for i in $(seq 1 60); do ready && return 0; sleep 2; done; echo "pipeline not ready"; return 1; }

waitready || exit 1
# Editor mất focus thì frame đứng: hai lệnh này giữ nó chạy, chỉ ghi đè trong Editor, không vào build.
# Trả lại ở mọi đường ra: override Run In Background ghi vào ProjectSettings/Packages/com.unity.pipeline.
# Unity ghi lại file config đó với xuống dòng LF dù giá trị đã về như cũ: chép lại bản trước khi chạy, chỉ khi khác mỗi xuống dòng.
PIPE_CONFIG="${PROJECT_PATH:-$PWD}/ProjectSettings/Packages/com.unity.pipeline/EditorPipelineConfig.json"
PIPE_SNAPSHOT="$(mktemp)"
[ -f "$PIPE_CONFIG" ] && cp "$PIPE_CONFIG" "$PIPE_SNAPSHOT"
restore_pipe_config() {
  if [ -s "$PIPE_SNAPSHOT" ] && [ -f "$PIPE_CONFIG" ]; then
    if cmp -s <(tr -d '\r' < "$PIPE_SNAPSHOT") <(tr -d '\r' < "$PIPE_CONFIG"); then cp "$PIPE_SNAPSHOT" "$PIPE_CONFIG"
    else echo "EditorPipelineConfig.json đổi giá trị sau lần chạy, giữ bản Unity ghi"; fi
  fi
  rm -f "$PIPE_SNAPSHOT"
  # Trong lượt chạy file mang giá trị tạm: ai stage lúc đó thì index giữ giá trị tạm dù file trên đĩa đã trả về.
  [ -f "$PIPE_CONFIG" ] && ! git -C "$(dirname "$PIPE_CONFIG")" diff --cached --quiet -- EditorPipelineConfig.json 2>/dev/null &&
    echo "EditorPipelineConfig.json đang nằm trong index: có thể bị stage giữa lượt chạy với giá trị tạm, soát git diff --cached trước khi commit"
  return 0
}
# Cờ --enabled từ com.unity.pipeline 1.0, bản trước là --enable. Từ 1.0 auto-tick bật sẵn: lúc trả lại thì để nguyên bật.
if cli editor.playmode set_run_in_background --enabled true; then  # unity-cli: ≥1.0
  cli editor set_auto_tick --enabled true  # unity-cli: ≥1.0
  trap 'cli editor.playmode set_run_in_background --enabled false; restore_pipe_config' EXIT  # unity-cli: ≥1.0
else
  cli editor.playmode set_run_in_background --enable true; cli editor set_auto_tick --enable true  # unity-cli: bản cũ
  trap 'cli editor.playmode set_run_in_background --enable false; cli editor set_auto_tick --enable false; restore_pipe_config' EXIT  # unity-cli: bản cũ
fi
cli editor.playmode stop
sleep 2; waitready || exit 1
# Đặt cỡ trước Play: game đọc cỡ màn lúc khởi động, đổi giữa Play thì layout tính theo màn cũ.
if [ -n "$SIZE" ]; then
  echo "return Horcrux.Editor.Probe.GameViewSize.Set($SIZE_W, $SIZE_H);" > "$WORK/size.cs"
  sized="$(prepare "$WORK/size.cs")" || { echo "không đặt được cỡ $SIZE, dừng trước khi vào Play:"; echo "$sized" | head -c 600; echo; rm -rf "$WORK"; exit 1; }
  echo "game view: $(echo "$sized" | head -c 200)"
fi
if [ -n "$DEVICE" ]; then
  echo "return Horcrux.Editor.Probe.SimulatorDevice.Set(\"$DEVICE\");" > "$WORK/device.cs"
  # chọn máy hỏng mà vẫn chạy thì đo nhầm máy đang chọn: dừng ở đây, in danh sách máy
  picked="$(prepare "$WORK/device.cs")" || { echo "không chọn được máy $DEVICE:"; echo "$picked" | grep -o 'Devices:[^"]*' | head -c 1500; echo; rm -rf "$WORK"; exit 1; }
  echo "device: $(echo "$picked" | head -c 300)"
fi
if [ "${PLAY_FROM_BUILD_SCENE:-0}" = "1" ]; then
  echo 'return Horcrux.Editor.Probe.PlayFrom.Arm();' > "$WORK/arm.cs"
  armed="$(prepare "$WORK/arm.cs")" || { echo "không đặt được scene khởi động, dừng trước khi vào Play:"; echo "$armed" | head -c 600; echo; rm -rf "$WORK"; exit 1; }
  echo "start scene: $(echo "$armed" | head -c 200)"
else
  # Editor mở scene trống (Untitled) mà không đặt PLAY_FROM_BUILD_SCENE=1 thì vào Play treo tới timeout: dừng ngay.
  echo 'var p = UnityEngine.SceneManagement.SceneManager.GetActiveScene().path; return string.IsNullOrEmpty(p) ? "UNTITLED" : p;' > "$WORK/scene.cs"
  active_scene="$(evalfile "$WORK/scene.cs")"
  if echo "$active_scene" | grep -q '"UNTITLED"'; then
    echo "playrun: Editor đang mở scene trống (Untitled); mở scene khởi động hoặc thêm PLAY_FROM_BUILD_SCENE=1"
    rm -rf "$WORK"; exit 1
  fi
fi
# Lượt chạy đi trên save thật của developer: chụp PlayerPrefs trước Play, trả sau khi thoát Play (game flush lúc thoát).
SNAP=""
if [ "${KEEP_SAVE:-0}" != "1" ]; then
  echo "return Horcrux.Editor.Probe.PrefsSnapshot.Take(@\"$(cygpath -w "$WORK/prefs.json")\");" > "$WORK/take.cs"
  took="$(evalfile "$WORK/take.cs")"
  if echo "$took" | grep -q 'prefs: chụp'; then SNAP="$WORK/prefs.json"; echo "$(echo "$took" | grep -o 'prefs: [^"]*')"
  else echo "không chụp được PlayerPrefs, lượt này giữ save nó để lại: $(echo "$took" | head -c 300)"; fi
fi
# Trả hỏng (Editor bận lệnh khác, mất kết nối) thì bản chụp chép cạnh file ra: thư mục tạm bị dọn ở đường thành công.
restore_save() {
  [ -n "$SNAP" ] || return 0
  echo "return Horcrux.Editor.Probe.PrefsSnapshot.Restore(@\"$(cygpath -w "$SNAP")\");" > "$WORK/restore.cs"
  local restored
  restored="$(evalfile "$WORK/restore.cs" | grep -o 'prefs: [^"]*')"
  if [ -n "$restored" ]; then echo "$restored"
  else
    mkdir -p "$(dirname "$DEST")"; cp "$SNAP" "$DEST.prefs.json"
    echo "KHÔNG trả được PlayerPrefs — save đang là bản lượt chạy để lại. Khi Editor rảnh, ngoài Play:"
    echo "  unity cmd --project-path \"$P\" script eval --code 'return Horcrux.Editor.Probe.PrefsSnapshot.Restore(@\"$(cygpath -w "$DEST.prefs.json")\");'"
  fi
  SNAP=""
}
# Lỗi console sau khi script xong (OnDestroy, dọn lúc thoát Play): LOG của PlayProbe đã đóng, đọc qua console_digest.py.
CURSOR=""
print_exit_log() {
  [ -n "$CURSOR" ] || return 0
  local digest
  digest="$(UNITY_CLI="$U" PROJECT_PATH="$P" python -X utf8 -I "$(dirname "$0")/console_digest.py" --since "$CURSOR" --level error --frames 1 --max 20 2>&1)"
  echo "$digest" | head -1 | grep -q '^entries 0 ' || { echo "EXIT:"; echo "$digest"; }
}
cli editor.playmode start
sleep 4; waitready || exit 1
if [ ${#CMD[@]} -gt 0 ]; then
  # Lệnh start bị từ chối khi Editor còn biên dịch mà không báo ra đây: hỏi lại tới khi đang Play thật, chưa thì start lại.
  playing=0
  for i in $(seq 1 15); do
    "$U" cmd --project-path "$P" --result-only script eval --code 'return "playing=" + UnityEngine.Application.isPlaying;' 2>&1 | grep -q 'playing=True' && { playing=1; break; }
    cli editor.playmode start; sleep 3; waitready
  done
  status=1
  if [ $playing -eq 1 ]; then "${CMD[@]}"; status=$?; else echo "không vào được Play, lệnh chưa chạy"; fi
  CURSOR="$("$U" cmd --project-path "$P" --result-only console status 2>/dev/null | grep -o '"cursor": [0-9]*' | grep -o '[0-9]*$')"
  cli editor.playmode stop
  sleep 2; waitready
  restore_save
  print_exit_log
  rm -rf "$WORK"
  exit $status
fi
started=0
for i in $(seq 1 10); do
  out=$(evalfile "$WORK/run.cs")
  echo "$out" | grep -q "\"$TOKEN\"" && { started=1; break; }
  # Lỗi compile, lệnh không có thì thử lại không bao giờ qua: dừng ngay, in đủ lỗi.
  echo "$out" | grep -qE 'Compilation Failed|REMOTE_COMMAND_NOT_FOUND' && { echo "$out"; break; }
  echo "retry eval: $(echo "$out" | head -c 200)"; sleep 3; waitready
done
if [ $started -eq 1 ]; then
  for i in $(seq 1 $((TIMEOUT / 3))); do
    [ -f "$OUT.done" ] && break
    # File ra đã ghi, đứng yên 30 giây mà không có cờ: script tự ghi file, chờ hết giờ cũng không có cờ.
    [ -f "$OUT" ] && [ $(($(date +%s) - $(stat -c %Y "$OUT"))) -ge 30 ] && { NOFLAG=1; break; }
    sleep 3
  done
  CURSOR="$("$U" cmd --project-path "$P" --result-only console status 2>/dev/null | grep -o '"cursor": [0-9]*' | grep -o '[0-9]*$')"
fi
cli editor.playmode stop
sleep 2; waitready
restore_save
[ $started -eq 1 ] || { echo "script không chạy, xem $WORK/run.cs"; exit 1; }
[ -z "${NOFLAG:-}" ] || { echo "file ra đã có mà thiếu cờ .done, dừng chờ: script phải ghi qua PlayProbe.Run; nội dung ở $OUT"; print_exit_log; exit 1; }
[ -f "$OUT.done" ] || { echo "timeout sau $TIMEOUT giây, xem $WORK"; print_exit_log; exit 1; }
mkdir -p "$(dirname "$DEST")"
mv "$OUT" "$DEST"
# Ảnh script ghi cạnh __OUT__ nằm trong thư mục tạm: dời về cạnh file ra trước khi dọn.
for shot in "$WORK"/*.png "$WORK"/*.jpg; do
  [ -f "$shot" ] && mv "$shot" "$(dirname "$DEST")/" && echo "ảnh: $(dirname "$DEST")/$(basename "$shot")"
done
rm -rf "$WORK"
echo "$DEST ($(wc -c < "$DEST") byte)"
# Trace thì không in thân (đọc bằng feeltrace.py); probe thì in phần kết quả trước LOG, tối đa 4 KB.
grep -q '^TRACE$' "$DEST" || sed '/^LOG$/,$d' "$DEST" | head -c 4096
# LOG bỏ dòng stack trace, gộp dòng lặp: lỗi của game không che kết quả.
echo "LOG:"
sed -n '/^LOG$/,/^TRACE$/p' "$DEST" | sed '1d;/^TRACE$/d;/^$/d' | grep -v -E '\(at |^[[:space:]]+at |:[^ ]+ \(.*\)$' | sort | uniq -c | sort -rn | head -20
print_exit_log
exit
}
