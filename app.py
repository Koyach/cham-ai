import streamlit as st
import google.generativeai as genai
import os
from dotenv import load_dotenv

# 環境変数の読み込み
load_dotenv()

# ページ設定
st.set_page_config(page_title="Cham AI - Digital Clone", layout="wide")

# Google API Keyの設定
api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    st.error("GOOGLE_API_KEYが設定されていません。.envファイルを確認してください。")
    st.stop()

genai.configure(api_key=api_key)

# モデル設定 (Gemini 1.5 Pro 推奨 - ロングコンテキスト対応)
generation_config = {
    "temperature": 1,
    "top_p": 0.95,
    "top_k": 64,
    "max_output_tokens": 8192,
}

model = genai.GenerativeModel(
    model_name="gemini-1.5-pro",
    generation_config=generation_config,
)

# サイドバー: 設定とデータ読み込み
with st.sidebar:
    st.header("設定")
    persona_name = st.text_input("模倣する人物の名前", value="Cham")
    
    st.subheader("スタイルデータ (ロングコンテキスト)")
    uploaded_files = st.file_uploader(
        "文章データをアップロード (.txt)", 
        type=["txt"], 
        accept_multiple_files=True
    )
    
    context_text = ""
    if uploaded_files:
        for uploaded_file in uploaded_files:
            stringio = uploaded_file.getvalue().decode("utf-8")
            context_text += f"---\n【{uploaded_file.name}】\n{stringio}\n---\n"
        st.success(f"{len(uploaded_files)}個のファイルを読み込みました。")
    else:
        st.info("dataフォルダ内のテキストも自動で読み込みます。")
        # dataフォルダからの読み込み
        data_dir = "data"
        if os.path.exists(data_dir):
            for filename in os.listdir(data_dir):
                if filename.endswith(".txt"):
                    with open(os.path.join(data_dir, filename), "r", encoding="utf-8") as f:
                        context_text += f"---\n【{filename}】\n{f.read()}\n---\n"

# セッションステートの初期化
if "messages" not in st.session_state:
    st.session_state.messages = []
if "chat_session" not in st.session_state:
    st.session_state.chat_session = None

# システムプロンプトの構築
system_instruction = f"""
あなたは「{persona_name}」という人物のデジタルクローンです。
以下の「参考テキスト」に含まれる文章のスタイル、口調、思考パターン、言葉遣いを完璧に模倣して会話してください。

【重要な指示】
1. 一人称や二人称は参考テキストに合わせてください。
2. 絵文字や記号の使い方、改行のリズムも真似てください。
3. 参考テキストにない知識について聞かれた場合は、「{persona_name}」ならどう答えるかを推測して答えてください。
4. 決してAIアシスタントとしての振る舞いを見せないでください。完全にその人物になりきってください。

=== 参考テキスト (ここからスタイルを学習してください) ===
{context_text}
=== 参考テキスト終了 ===
"""

# チャット履歴の表示
st.title(f"💬 {persona_name} AI")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ユーザー入力
if prompt := st.chat_input("メッセージを入力..."):
    # ユーザーのメッセージを表示
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 応答の生成
    try:
        # チャットセッションがなければ開始、またはコンテキストが変わったらリセット
        # (簡易的な実装として、毎回履歴を含めて送信する方式をとります)
        
        history_for_gemini = []
        # システムプロンプトを最初のユーザーメッセージの前に擬似的にコンテキストとして入れる工夫
        # Gemini APIでは system_instruction を使うのがベストだが、ここでは簡易的にhistoryに含めるか、GenerativeModel生成時に指定する
        
        # モデルのsystem_instructionを更新して再生成
        model = genai.GenerativeModel(
            model_name="gemini-1.5-pro",
            generation_config=generation_config,
            system_instruction=system_instruction
        )
        
        chat = model.start_chat(history=[
            {"role": "user" if m["role"] == "user" else "model", "parts": [m["content"]]}
            for m in st.session_state.messages[:-1] # 最新のメッセージ以外を履歴とする
        ])
        
        response = chat.send_message(prompt)
        response_text = response.text
        
        # 応答を表示
        with st.chat_message("assistant"):
            st.markdown(response_text)
        
        st.session_state.messages.append({"role": "assistant", "content": response_text})

    except Exception as e:
        st.error(f"エラーが発生しました: {e}")
