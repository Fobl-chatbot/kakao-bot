from flask import Flask, request, jsonify
import re
import requests

app = Flask(__name__)

# [선택 설정] 고객이 입력한 정보를 받을 관리자 슬랙(Slack) 웹훅 URL
# 아직 슬랙 웹훅이 없다면 아래 따옴표 안의 글자는 그대로 두셔도 에러 없이 정상 작동합니다.
SLACK_WEBHOOK_URL = "여기에_슬랙_웹훅_URL_입력"

def is_valid_email(email):
    """이메일 형식이 올바른지 확인하는 함수"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

@app.route('/', methods=['GET'])
def health_check():
    """서버가 깨어있는지 확인하는 용도"""
    return "카카오톡 챗봇 스킬 서버가 정상 작동 중입니다!", 200

@app.route('/kakao-skill', methods=['POST'])
def kakao_skill():
    body = request.get_json()
    
    # 1. 카카오톡 오픈빌더에서 넘겨준 고객 입력값 꺼내기
    params = body.get('action', {}).get('params', {})
    user_id = body.get('userRequest', {}).get('user', {}).get('id', '알수없음')
    
    inquiry_type = params.get('inquiry_type', '미선택')  # 체크리스트(버튼) 선택값
    user_email = params.get('user_email', '').strip()    # 고객이 입력한 이메일

    # 2. 이메일 유효성 최종 검증 (형식이 틀리거나 비어있으면 상담원 연결 차단)
    if not user_email or not is_valid_email(user_email):
        return jsonify({
            "version": "2.0",
            "template": {
                "outputs": [
                    {
                        "simpleText": {
                            "text": "올바른 이메일 주소 형식이 아닙니다.\n상담원 연결을 위해 정확한 이메일을 다시 입력해 주세요.\n(예: help@company.com)"
                        }
                    }
                ]
            }
        })

    # 3. 검증 통과! 우리 쪽(슬랙 등)으로 고객 선택값과 이메일 알림 발송
    message_to_admin = (
        f"🚨 [신규 카카오톡 상담 접수]\n"
        f"• 문의 유형: {inquiry_type}\n"
        f"• 고객 이메일: {user_email}\n"
        f"• 카카오 유저ID: {user_id}"
    )
    
    if SLACK_WEBHOOK_URL.startswith("http"):
        try:
            requests.post(SLACK_WEBHOOK_URL, json={"text": message_to_admin}, timeout=3)
        except Exception:
            pass  # 알림 전송에 실패해도 고객 상담 연결은 정상 진행되도록 예외 처리

    # 4. 고객 카카오톡 화면에 '상담원 연결하기' 버튼 노출
    return jsonify({
        "version": "2.0",
        "template": {
            "outputs": [
                {
                    "basicCard": {
                        "title": "상담 접수 정보 확인 완료",
                        "description": f"• 문의 유형: {inquiry_type}\n• 이메일: {user_email}\n\n아래 버튼을 누르시면 상담원과 연결됩니다.",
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