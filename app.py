import streamlit as st
import fitz  # PyMuPDF
from PIL import Image
import io # メモリ上でファイルを扱うため

# --- ページの基本設定 ---
st.set_page_config(
    page_title="PDF ページ結合ツール",
    page_icon="📄",
    layout="wide"
)

st.title('PDF ページ結合ツール 📄')

# --- 1. ファイルアップロード ---
st.subheader("1. PDFファイルをアップロード")
uploaded_files = st.file_uploader("結合したいPDFファイルをすべてアップロードしてください",
                                  type="pdf",
                                  accept_multiple_files=True)

# アップロードされたファイルがある場合のみ処理を進める
if uploaded_files:
    pdf_docs = {}
    pdf_names = []

    # アップロードされたファイルをメモリ上で開く
    for uploaded_file in uploaded_files:
        file_stream = io.BytesIO(uploaded_file.getvalue())
        pdf_docs[uploaded_file.name] = fitz.open(stream=file_stream, filetype="pdf")
        pdf_names.append(uploaded_file.name)

    # --- 2. 結合ページ数の指定 ---
    st.subheader("2. 作成したい合計ページ数を指定")
    num_pages = st.number_input("合計ページ数:", min_value=1, value=3, step=1)

    page_definitions = []

    st.subheader("3. 結合するページを選択 (ページ番号は1始まり)")
    st.info("ファイルやページ番号を変更すると、プレビューが自動で更新されます。")

    # --- 3. 各ページの定義 ---
    for i in range(num_pages):
        st.markdown(f"--- \n #### ページ {i + 1} の設定")

        col1, col2 = st.columns([2, 1])

        with col1:
            # ファイル選択ドロップダウン
            selected_file = st.selectbox(f"ファイルを選択", pdf_names, key=f"file_{i}")

        with col2:
            # ページ番号選択 (st.selectbox)
            doc = pdf_docs[selected_file]
            max_pages = len(doc)
            # 選択肢は [1, 2, 3, ...]
            page_options = list(range(1, max_pages + 1))

            # 変更点：
            # デフォルトを「現在のページ番号(i+1) + 1」 (つまり i + 2) にする
            default_page_selection = min(i + 2, max_pages)

            # selectboxのindexは0始まりなので、選択したい値(1始まり)から1を引く
            default_index = default_page_selection - 1

            # st.selectboxは選択された「値」を返す (例: 1, 2, 3...)
            page_num_1_based = st.selectbox(f"ページ番号 (1〜{max_pages})",
                                            options=page_options,
                                            index=default_index, # 初期値を設定
                                            key=f"page_{i}")

            # 内部処理のため0始まりに変換
            page_num = page_num_1_based - 1

        # サムネイル表示
        try:
            page = doc.load_page(page_num)
            pix = page.get_pixmap(matrix=fitz.Matrix(0.8, 0.8))
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            st.image(img, caption=f"プレビュー: {selected_file} ( {page_num + 1} ページ目)", width=600)
        except Exception as e:
            st.error(f"ページ {page_num + 1} のプレビューが読み込めません: {e}")

        page_definitions.append((selected_file, page_num))

    st.markdown("---") # 最後の区切り線

    # --- 4. 結合ボタン ---
    if st.button("PDFを結合", type="primary"):
        with st.spinner('結合中です...'):
            output_pdf = fitz.open()

            for (selected_file, page_num) in page_definitions:
                doc = pdf_docs[selected_file]
                if 0 <= page_num < len(doc):
                    output_pdf.insert_pdf(doc, from_page=page_num, to_page=page_num)
                else:
                    st.warning(f"⚠️ {selected_file} のページ {page_num + 1} は存在しません。スキップしました。")

            # --- 5. メモリ上でPDFを保存し、ダウンロードボタンを生成 ---
            output_buffer = io.BytesIO()
            output_pdf.save(output_buffer)
            output_pdf.close()

            st.success("✅ 結合完了！")

            # ダウンロードボタン
            st.download_button(
                label="結合したPDFをダウンロード",
                data=output_buffer.getvalue(),
                file_name="merged_selected_pages.pdf",
                mime="application/pdf"
            )
else:
    st.info("⬆️ まずはPDFファイルをアップロードしてください。")
