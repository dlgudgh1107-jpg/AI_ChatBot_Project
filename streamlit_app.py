import streamlit as st
from streamlit_calendar import calendar

from rag import (
    get_calendar_events,
    ask_detail,
)

st.set_page_config(
    page_title="여름 축제 챗봇",
    page_icon="🎉",
    layout="wide"
)

# ---------------------------------------------------
# Session State
# ---------------------------------------------------

if "selected_festival" not in st.session_state:
    st.session_state.selected_festival = None

if "festival_summary" not in st.session_state:
    st.session_state.festival_summary = None

if "selected_event" not in st.session_state:
    st.session_state.selected_event = None

if "messages" not in st.session_state:
    st.session_state.messages = []
# =====================================================
# 메인 화면 (캘린더)
# =====================================================

if st.session_state.selected_festival is None:

    st.title("🎉 여름 축제 캘린더")

    left, right = st.columns([3, 1])

    events = get_calendar_events()

    calendar_events = []

    colors = [
        "#E53935",
        "#1E88E5",
        "#43A047",
        "#FB8C00",
        "#8E24AA",
        "#00ACC1",
        "#FDD835",
        "#6D4C41",
        "#3949AB"
    ]

    for idx, event in enumerate(events):

        color = colors[idx % len(colors)]

        calendar_events.append({
            "title": event["title"],
            "start": event["start"],
            "end": event["end"],

            "backgroundColor": color,
            "borderColor": color,
            "textColor": "white"
        })

    with left:

        calendar_state = calendar(
            events=calendar_events,
            options={
                "locale": "ko",

                "initialView": "dayGridMonth",

                "height": 700,

                # today 버튼 제거
                "headerToolbar": {
                    "left": "prev",
                    "center": "title",
                    "right": "next"
                },

                # list 버튼 제거
                "views": {
                    "dayGridMonth": {
                        "buttonText": "월"
                    }
                },

                # 축제 끝나는 날짜도 색칠
                "displayEventEnd": True,

                # 날짜칸 높이
                "fixedWeekCount": False,
                
            },
            custom_css="""
        .fc-prev-button,
        .fc-next-button{
            background:#4F46E5 !important;
            border:none !important;
        }

        .fc-toolbar-title{
            font-size:30px !important;
            font-weight:bold !important;
        }
        """,
            key="festival_calendar"
        )

    if calendar_state is not None:

        clicked = calendar_state.get("eventClick")

        if clicked:

            festival = clicked["event"]["title"]

            st.session_state.selected_event = None

            for event in events:

                if event["title"] == festival:

                    st.session_state.selected_event = event
                    break
    with right:

        if st.session_state.selected_event:

            event = st.session_state.selected_event

            st.subheader("축제 정보")

            with st.container(border=True):

                st.markdown(f"### 🎉 {event['title']}")

                st.write(f"📅 {event['start']} ~ {event['end']}")

                st.button(
                    "🔍 자세히 보기",
                    key=event["title"],
                    use_container_width=True,
                    on_click=lambda e=event: (
                        st.session_state.update({
                            "selected_festival": e["title"],
                            "festival_summary": e["summary"]
                        })
                    )
                )

        else:

            st.info("달력에서 축제를 선택하세요.")

# =====================================================
# 상세 화면
# =====================================================

else:

    st.title(st.session_state.selected_festival)

    st.info(st.session_state.festival_summary)

    if st.button("← 캘린더로 돌아가기"):

        st.session_state.selected_festival = None
        st.session_state.festival_summary = None
        st.session_state.selected_event = None
        st.session_state.messages = []

        st.rerun()

    st.divider()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("궁금한 내용을 입력하세요.")

    if question:

        # 사용자 메시지 출력
        st.session_state.messages.append(
            {"role": "user", "content": question}
        )

        with st.chat_message("user"):
            st.markdown(question)

        # AI 응답
        with st.chat_message("assistant"):
            with st.spinner("생각하는 중..."):
                answer = ask_detail(
                    question,
                    st.session_state.selected_festival
                    )
            st.markdown(answer)

        # 대화 저장
        st.session_state.messages.append(
            {"role": "assistant", "content": answer}
        )