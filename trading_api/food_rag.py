import os
import snowflake.connector
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

llm         = None
chain       = None
vectorstore = None

def get_chain():
    global llm, chain, vectorstore

    if chain is not None:
        return chain

    print("Loading food data from Snowflake...")
    conn = snowflake.connector.connect(
        account=os.environ['SNOWFLAKE_ACCOUNT'],
        user=os.environ['SNOWFLAKE_USER'],
        password=os.environ['SNOWFLAKE_PASSWORD'],
        warehouse='FOOD_WH',
        database='FOOD_DB',
        schema='CLEAN'
    )
    cur = conn.cursor()
    cur.execute("""
        SELECT name, calories, protein, carbs, fat,
               fiber, sugar, nutrition_category
        FROM FOODS LIMIT 500
    """)
    rows = cur.fetchall()
    conn.close()
    print(f"Loaded {len(rows)} foods")

    docs = [Document(
        page_content=f"Food: {r[0]}\nCalories: {r[1]} kcal\nProtein: {r[2]}g\nCarbs: {r[3]}g\nFat: {r[4]}g\nFiber: {r[5]}g\nSugar: {r[6]}g\nCategory: {r[7]}",
        metadata={"food_name": r[0], "category": r[7]}
    ) for r in rows]

    embeddings  = OpenAIEmbeddings()
    vectorstore = Chroma.from_documents(docs, embeddings)
    retriever   = vectorstore.as_retriever(search_kwargs={"k": 5})

    llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)

    prompt = ChatPromptTemplate.from_messages([
        ("system", "Answer using only this food data:\n{context}"),
        ("human", "{question}")
    ])

    chain = (
        {"context": retriever, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )
    print("RAG chain ready!")
    return chain

async def ask_question(question: str) -> dict:
    try:
        c      = get_chain()
        answer = c.invoke(question)
        return {
            "question": question,
            "answer":   answer,
            "sources":  []
        }
    except Exception as e:
        print(f"RAG error: {e}")
        return {
            "question": question,
            "answer":   f"Error: {str(e)}",
            "sources":  []
        }