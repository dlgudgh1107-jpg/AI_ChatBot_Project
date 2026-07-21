# pdf 파일 읽어들이기

from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
import re

from llm_loader import init_custom_llm

#현재 실행 중인 파이썬 파일이 있는 폴더의 절대 경로
BASE_DIR = Path(__file__).resolve().parent

# llm
llm = init_custom_llm()

# 임베딩
embedding = HuggingFaceEmbeddings(
    model_name="BAAI/bge-m3"
)

# 스플리터
splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=100
)

# 요약 document
summary_documents = []

# pdf 요약 함수
def make_summary(text):

    prompt = f"""
다음은 축제 안내문이다.

아래 형식으로만 요약하라.

축제명:
개최기간:
장소:
축제소개:

다음 규칙을 꼭 지켜라.

1. 개최 기간은 축제가 열리는 전체 기간을 쓴다.
2. 장소는 주요 장소를 모두 포함하는 곳의 지명을 쓴다.
3. 축제 소개는 주요 프로그램, 추천 대상들을 포함해서 150자 이내로 요약한다.
4.개최기간은 반드시 YYYY-MM-DD ~ YYYY-MM-DD 형식으로 작성한다.
  예시) 2026-07-19 ~ 2026-08-04

----------------
{text}
"""

    return llm.invoke(prompt).content

def extract_period(summary):

    m = re.search(
        r"(\d{4}-\d{2}-\d{2})\s*~\s*(\d{4}-\d{2}-\d{2})",
        summary,
    )

    if m:
        return m.group(1), m.group(2)

    return "", ""

for pdf_file in BASE_DIR.glob("*.pdf"):

    print(pdf_file.name)

    loader = PyPDFLoader(str(pdf_file))
    pages = loader.load()

    full_text = "\n".join(page.page_content for page in pages)

    festival = pdf_file.stem

    # -----------------------------
    # Summary 생성
    # -----------------------------
    summary = make_summary(full_text)
    start_date, end_date = extract_period(summary)

    summary_documents.append(
        Document(
            page_content=summary,
            metadata={
                "festival": festival,
                "start": start_date,
                "end": end_date
            }
        )
    )

    # -----------------------------
    # Detail Chunk 생성
    # -----------------------------
    chunks = splitter.split_documents(pages)

    for i, chunk in enumerate(chunks):

        chunk.metadata.update({

            "festival": festival,

            "chunk_id": i
        })

    # -------------------
    # 축제별 DB 생성
    # -------------------
    detail_path = BASE_DIR / "detail_db" / festival

    Chroma.from_documents(
        documents=chunks,
        embedding=embedding,
        persist_directory=str(detail_path)
    )


print(summary_documents)


# =====================================================
# Summary DB
# =====================================================

summary_db = Chroma.from_documents(
    documents=summary_documents,
    embedding=embedding,
    persist_directory=str(BASE_DIR / "summary_db")
)

print("Summary DB 저장 완료")