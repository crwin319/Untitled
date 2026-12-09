import platform
import random
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st


# 1. 시각화 한글 폰트 설정 함수
def set_korean_font():
    """운영체제에 맞는 한글 폰트를 설정하여 그래프 깨짐을 방지합니다."""
    os_name = platform.system()
    if os_name == "Windows":
        plt.rc("font", family="Malgun Gothic")
    elif os_name == "Darwin":  # macOS
        plt.rc("font", family="AppleGothic")
    else:  # Linux 등
        plt.rc("font", family="NanumGothic")
    plt.rcParams["axes.unicode_minus"] = False


# 2. 세션 상태 초기화 함수
def init_session_state():
    """앱 실행에 필요한 session_state 변수들을 초기화합니다."""
    if "vocab_df" not in st.session_state:
        # 기본 예시 단어 제공
        st.session_state.vocab_df = pd.DataFrame({
            "word": ["apple", "elaborate", "serendipity", "ephemeral", "resilient"],
            "meaning": ["사과", "정교한", "뜻밖의 행운", "덧없는", "회복력이 있는"],
        })
    if "card_idx" not in st.session_state:
        st.session_state.card_idx = 0
    if "card_flipped" not in st.session_state:
        st.session_state.card_flipped = False
    if "quiz_questions" not in st.session_state:
        st.session_state.quiz_questions = []
    if "quiz_result" not in st.session_state:
        st.session_state.quiz_result = None  # {"correct": int, "total": int, "wrong_words": list}
    if "review_questions" not in st.session_state:
        st.session_state.review_questions = []


# 3. 단어 등록 및 CSV 업로드 섹션
def render_upload_and_input():
    """CSV 파일 업로드 및 단어/뜻 직접 입력 UI를 처리합니다."""
    st.header("1. 단어장 파일 업로드 및 직접 입력")
    col1, col2 = st.columns(2)

    # CSV 파일 업로드 (열 이름: word, meaning)
    with col1:
        uploaded_file = st.file_uploader("CSV 파일 업로드 (word, meaning 열 필요)", type=["csv"])
        if uploaded_file is not None:
            try:
                new_df = pd.read_csv(uploaded_file)
                if {"word", "meaning"}.issubset(new_df.columns):
                    new_df = new_df[["word", "meaning"]].dropna().astype(str)
                    st.session_state.vocab_df = pd.concat(
                        [st.session_state.vocab_df, new_df]
                    ).drop_duplicates(subset=["word"], keep="last").reset_index(drop=True)
                    st.success("CSV 단어장이 성공적으로 반영되었습니다.")
                else:
                    st.error("CSV 파일에 'word'와 'meaning' 컬럼이 포함되어야 합니다.")
            except Exception as e:
                st.error(f"파일 읽기 오류: {e}")

    # 단어 직접 입력
    with col2:
        with st.form("add_word_form", clear_on_submit=True):
            word_input = st.text_input("영어 단어")
            meaning_input = st.text_input("한국어 뜻")
            submitted = st.form_submit_button("단어 추가")
            if submitted and word_input.strip() and meaning_input.strip():
                new_row = pd.DataFrame({
                    "word": [word_input.strip()],
                    "meaning": [meaning_input.strip()],
                })
                st.session_state.vocab_df = pd.concat(
                    [st.session_state.vocab_df, new_row]
                ).drop_duplicates(subset=["word"], keep="last").reset_index(drop=True)
                st.success(f"'{word_input.strip()}' 단어가 추가되었습니다.")


# 4. 등록된 단어장 출력 섹션
def render_vocab_list():
    """현재 등록된 전체 단어장을 표 형태로 보여줍니다."""
    st.header("2. 등록된 단어장")
    df = st.session_state.vocab_df
    st.caption(f"총 {len(df)}개의 단어가 등록되어 있습니다.")
    st.dataframe(df, use_container_width=True, hide_index=True)


# 5. 단어 암기 카드(플래시카드) 섹션
def render_flashcards():
    """카드를 클릭해 앞면(영어)과 뒷면(한국어 뜻)을 뒤집어 학습하는 기능입니다."""
    st.header("3. 단어 암기 카드")
    df = st.session_state.vocab_df
    if df.empty:
        st.warning("단어장이 비어 있습니다. 단어를 먼저 등록해 주세요.")
        return

    # 인덱스 범위 보정
    st.session_state.card_idx %= len(df)
    current_row = df.iloc[st.session_state.card_idx]

    # 앞/뒷면 표시 텍스트 결정
    display_text = current_row["meaning"] if st.session_state.card_flipped else current_row["word"]
    side_label = "한국어 뜻 (클릭하여 영어 보기)" if st.session_state.card_flipped else "영어 단어 (클릭하여 뜻 보기)"

    # 카드 UI (클릭 시 뒤집힘)
    st.caption(f"카드 {st.session_state.card_idx + 1} / {len(df)} — {side_label}")
    if st.button(f"📌 {display_text}", key="flip_card_btn", use_container_width=True):
        st.session_state.card_flipped = not st.session_state.card_flipped
        st.rerun()

    # 이전 / 다음 카드 이동 버튼
    prev_col, next_col = st.columns(2)
    with prev_col:
        if st.button("⬅️ 이전 단어", use_container_width=True):
            st.session_state.card_idx = (st.session_state.card_idx - 1) % len(df)
            st.session_state.card_flipped = False
            st.rerun()
    with next_col:
        if st.button("다음 단어 ➡️", use_container_width=True):
            st.session_state.card_idx = (st.session_state.card_idx + 1) % len(df)
            st.session_state.card_flipped = False
            st.rerun()


# 6. 퀴즈 문제 생성 헬퍼 함수
def generate_quiz_items(target_df, all_df, q_type, num_q):
    """주어진 단어 목록에서 무작위로 객관식/주관식 퀴즈 데이터를 생성합니다."""
    sampled = target_df.sample(n=min(num_q, len(target_df)), replace=False).reset_index(drop=True)
    questions = []
    all_meanings = all_df["meaning"].tolist()

    for _, row in sampled.iterrows():
        # 혼합형일 경우 문제마다 무작위로 유형 선택
        current_type = random.choice(["객관식", "주관식"]) if q_type == "혼합" else q_type

        # 객관식 보기가 4개 미만일 경우 주관식으로 자동 전환
        if current_type == "객관식" and len(set(all_meanings)) >= 4:
            distractors = random.sample([m for m in set(all_meanings) if m != row["meaning"]], 3)
            options = distractors + [row["meaning"]]
            random.shuffle(options)
            questions.append({
                "word": row["word"],
                "answer": row["meaning"],
                "type": "객관식",
                "options": options,
            })
        else:
            questions.append({
                "word": row["word"],
                "answer": row["meaning"],
                "type": "주관식",
                "options": [],
            })
    return questions


# 7. 영어 단어 퀴즈 섹션
def render_quiz():
    """퀴즈 설정, 출제, 채점 및 정답률 계산을 수행합니다."""
    st.header("4. 영어 단어 퀴즈")
    df = st.session_state.vocab_df
    if len(df) < 1:
        st.warning("퀴즈를 출제할 단어가 없습니다.")
        return

    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        quiz_type = st.selectbox("퀴즈 유형", ["객관식", "주관식", "혼합"])
    with col2:
        num_questions = st.number_input("문제 수", min_value=1, max_value=len(df), value=min(5, len(df)))
    with col3:
        st.write("")
        st.write("")
        if st.button("퀴즈 생성", use_container_width=True):
            st.session_state.quiz_questions = generate_quiz_items(df, df, quiz_type, num_questions)
            st.session_state.quiz_result = None

    # 생성된 퀴즈 폼 출력
    if st.session_state.quiz_questions:
        with st.form("main_quiz_form"):
            user_answers = []
            for idx, q in enumerate(st.session_state.quiz_questions):
                st.markdown(f"**Q{idx + 1}. '{q['word']}'의 뜻은?**")
                if q["type"] == "객관식":
                    ans = st.radio("보기 선택", q["options"], key=f"q_{idx}", label_visibility="collapsed")
                else:
                    ans = st.text_input("한국어 뜻 입력", key=f"q_{idx}", label_visibility="collapsed")
                user_answers.append(ans)

            if st.form_submit_button("정답 제출 및 채점"):
                correct_cnt = 0
                wrong_words = []
                for q, u_ans in zip(st.session_state.quiz_questions, user_answers):
                    # 공백 제거 후 정답 비교
                    if u_ans.strip() == q["answer"].strip():
                        correct_cnt += 1
                    else:
                        wrong_words.append({"word": q["word"], "meaning": q["answer"], "user_answer": u_ans})

                total_cnt = len(st.session_state.quiz_questions)
                st.session_state.quiz_result = {
                    "correct": correct_cnt,
                    "total": total_cnt,
                    "wrong_words": wrong_words,
                }
                # 오답 복습 퀴즈 초기화
                st.session_state.review_questions = []

    # 채점 결과 출력
    if st.session_state.quiz_result:
        res = st.session_state.quiz_result
        accuracy = (res["correct"] / res["total"]) * 100
        st.success(f"채점 완료! 총 {res['total']}문제 중 {res['correct']}문제 정답 (정답률: {accuracy:.1f}%)")


# 8. 학습 결과 시각화 섹션
def render_visualization():
    """퀴즈 정답 및 오답 비율을 원형 차트(Pie Chart)로 시각화합니다."""
    st.header("5. 학습 결과 시각화")
    res = st.session_state.quiz_result
    if not res:
        st.info("퀴즈를 완료하면 정답 및 오답 비율 그래프가 표시됩니다.")
        return

    correct = res["correct"]
    wrong = res["total"] - correct

    fig, ax = plt.subplots(figsize=(5, 3.5))
    labels = [f"정답 (Correct: {correct})", f"오답 (Wrong: {wrong})"]
    sizes = [correct, wrong]
    colors = ["#4CAF50", "#FF5252"]

    # 0인 항목이 있어도 깨지지 않도록 처리
    ax.pie(
        sizes,
        labels=labels,
        autopct="%1.1f%%",
        startangle=90,
        colors=colors,
        textprops={"fontsize": 11},
    )
    ax.set_title("영어 단어 퀴즈 정답률 분석 (Quiz Result)", fontsize=13, pad=12)
    ax.axis("equal")

    st.pyplot(fig)


# 9. 오답 노트 및 오답 복습 퀴즈 섹션
def render_wrong_note_and_review():
    """틀린 단어를 오답 노트로 보여주고, 해당 단어들로 복습 퀴즈를 진행합니다."""
    st.header("6. 오답 복습")
    res = st.session_state.quiz_result
    if not res:
        st.info("퀴즈 응시 후 틀린 단어가 있으면 오답 노트가 생성됩니다.")
        return

    wrong_list = res["wrong_words"]
    if not wrong_list:
        st.balloons()
        st.success("틀린 문제가 없습니다! 완벽하게 학습하셨습니다.")
        return

    # 오답 노트 테이블 출력
    st.subheader("📝 오답 노트")
    wrong_df = pd.DataFrame(wrong_list)
    wrong_df.columns = ["영어 단어", "정답(뜻)", "내가 쓴 답"]
    st.dataframe(wrong_df, use_container_width=True, hide_index=True)

    # 오답 복습 퀴즈 시작 버튼
    st.subheader("🔁 오답 복습 퀴즈")
    if st.button("오답 단어만 다시 퀴즈 풀기"):
        target_df = pd.DataFrame(wrong_list)[["word", "meaning"]]
        st.session_state.review_questions = generate_quiz_items(
            target_df, st.session_state.vocab_df, "혼합", len(target_df)
        )

    if st.session_state.review_questions:
        with st.form("review_quiz_form"):
            rev_answers = []
            for idx, q in enumerate(st.session_state.review_questions):
                st.markdown(f"**[복습 {idx + 1}] '{q['word']}'의 뜻은?**")
                if q["type"] == "객관식":
                    ans = st.radio("보기 선택", q["options"], key=f"rev_{idx}", label_visibility="collapsed")
                else:
                    ans = st.text_input("한국어 뜻 입력", key=f"rev_{idx}", label_visibility="collapsed")
                rev_answers.append(ans)

            if st.form_submit_button("복습 채점하기"):
                rev_correct = sum(
                    1 for q, u_ans in zip(st.session_state.review_questions, rev_answers)
                    if u_ans.strip() == q["answer"].strip()
                )
                total_rev = len(st.session_state.review_questions)
                st.info(f"오답 복습 결과: {total_rev}문제 중 {rev_correct}문제 정답! (정답률: {(rev_correct / total_rev) * 100:.1f}%)")


# 10. 메인 실행 함수
def main():
    st.set_page_config(page_title="영어 단어 암기 및 퀴즈", layout="centered")
    set_korean_font()
    init_session_state()

    st.title("📚 영어 단어 암기 및 퀴즈 프로그램")
    st.divider()

    # 요구사항 순서대로 화면 배치
    render_upload_and_input()
    st.divider()
    render_vocab_list()
    st.divider()
    render_flashcards()
    st.divider()
    render_quiz()
    st.divider()
    render_visualization()
    st.divider()
    render_wrong_note_and_review()


if __name__ == "__main__":
    main()