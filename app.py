import os
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

# 코드에 직접 적지 않고 Render 서버의 비밀 금고(환경변수)에서 불러옵니다.
SLACK_WEBHOOK_URL = os.environ.get("SLACK_WEBHOOK_URL", "")
SECRET_TOKEN = os.environ.get("SECRET_TOKEN", "")

@app.route('/', methods=['GET'])
def health_check():
    return "카카오톡 슬랙 알림 서버 정상 작동 중", 200

@app.route('/kakao-skill', methods=['POST'])
def kakao_skill():
    # 1. 보안 검사: 오픈빌더 URL에 설정한 비밀 열쇠가 맞는지 확인 (외부 스팸 차단)
    if SECRET_TOKEN and request.args.get("token") != SECRET_TOKEN:
        return jsonify({"error": "권한 없음"}), 403

    # 2. 안전한 데이터 추출 (비정상 데이터로 인한 서버 다운 방지)
    body = request.get_json(silent=True) or {}
    user_req = body.get('userRequest')
    if not isinstance(user_req, dict):
        return jsonify({"error": "잘못된 요청 형식"}), 400

    utterance = str(user_req.get('utterance', '상담원 연결 요청')).strip()[:500]
    user_id = str(user_req.get('user', {}).get('id', '알수없음'))[:100]

    # 슬랙 멘션 테러(@channel 등) 방지를 위해 특수기호 변환
    safe_utterance = utterance.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    # 3. 내 슬랙으로 비공개 알림 전송
    slack_message = (
        f"🚨 *[카카오톡 상담원 연결 요청]*\n"
        f"• *고객 발화/버튼:* {safe_utterance}\n"
        f"• *고객 식별ID:* `{user_id}`"
    )
    
    if SLACK_WEBHOOK_URL.startswith("https://hooks.slack.com/"):
        try:
            requests.post(SLACK_WEBHOOK_URL, json={"text": slack_message}, timeout=3)
        except Exception:
            pass

    # 4. 고객 카카오톡 화면에 실제 상담원 연결 플러그인 버튼 제공
    return jsonify({
        "version": "2.0",
        "template": {
            "outputs": [
                {
                    "basicCard": {
                        "title": "상담원 연결 안내",
                        "description": "담당자에게 상담 요청 알림이 전달되었습니다.\n아래 버튼을 누르시면 상담원과 연결됩니다.",
                        "buttons": [
                            {
                                "action": "operator",
                                "label": "상담원 연결하기"
                            }
                        ]
                    }
                }
            ]
        }
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
