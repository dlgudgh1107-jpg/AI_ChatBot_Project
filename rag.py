from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from datetime import datetime

import sys
from pathlib import Path

# 현재 실행 중인 파이썬 파일이 있는 폴더의 절대 경로
sys.path.append(str(Path(__file__).resolve().parent))

from llm_loader import init_custom_llm
llm = init_custom_llm()

# 이미 만들어진 크로마 DB 객체 생성
embedding = HuggingFaceEmbeddings(
    model_name="BAAI/bge-m3"
)

# 현재 rag.py가 있는 폴더
BASE_DIR = Path(__file__).resolve().parent

# db 폴더
SUMMARY_DB = BASE_DIR / "summary_db"
DETAIL_DB = BASE_DIR / "detail_db"

# summary db
summary_db = Chroma(
    persist_directory=str(SUMMARY_DB),
    embedding_function=embedding
)

# summary 검색기
summary_retriever = summary_db.as_retriever(
    search_kwargs={"k":7}
)

prompt = ChatPromptTemplate.from_template(
"""
당신은 대한민국 여름축제 정보를 알려주는 AI입니다.

아래 문서를 참고하여 답변하세요.

문서

{context}

질문

{question}
"""
)

chain = prompt | llm | StrOutputParser()

filter_prompt = ChatPromptTemplate.from_template("""
당신은 축제 검색 AI입니다.

사용자의 질문과 축제 정보를 보고
질문과 관련 있으면 YES,
관련 없으면 NO만 출력하세요.

질문
{question}

축제 정보
{summary}
""")

filter_chain = filter_prompt | llm | StrOutputParser()

# 축제 목록 검색
def search_festival(question):

    docs = summary_retriever.invoke(question)

    festivals = []

    added = set()

    for doc in docs:

        festival = doc.metadata["festival"]

        if festival in added:
            continue
        
        result = filter_chain.invoke({
            "question": question,
            "summary": doc.page_content
        }).strip().upper()

        if not result.startswith("YES"):
            continue

        festivals.append(
            {
                "festival": festival,
                "summary": doc.page_content
            }
        )

        added.add(festival)

    return festivals

# 축제 상세 질문
def ask_detail(question, festival):

    detail_db = Chroma(
        persist_directory=str(DETAIL_DB / festival),
        embedding_function=embedding
    )

    detail_retriever = detail_db.as_retriever(
        search_kwargs={"k":7}
    )

    docs = detail_retriever.invoke(question)

    context = "\n\n".join(doc.page_content for doc in docs)

    answer = chain.invoke(
        {
            "context": context,
            "question": question
        }
    )

    return answer

def get_calendar_events():

    docs = summary_db.get(include=["documents", "metadatas"])

    events = []

    for summary, meta in zip(docs["documents"], docs["metadatas"]):

        start = meta.get("start", "")
        end = meta.get("end", "")

        if start == "" or end == "":
            continue

        events.append(
            {
                "title": meta["festival"],
                "start": start,
                "end": end,
                "summary": summary,
            }
        )

    return events