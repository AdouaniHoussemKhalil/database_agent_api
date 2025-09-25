import re
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from core.database import get_database_schema, execute_sql_query
from langchain_community.llms import Ollama 
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain

encoder = SentenceTransformer("all-MiniLM-L6-v2")
dimension = 384 
index = faiss.IndexFlatL2(dimension)
stored_questions = []
stored_queries = []

llm = Ollama(model="deepseek-r1:1.5b")

def correct_sql_query(sql_query, error_message, schema_index, name_to_original):
    match = re.search(r"Nom de colonne non valide\xa0: '(\w+)'", error_message)
    if match:
        incorrect_name = match.group(1)
        corrected_name = find_closest_name_faiss(incorrect_name, schema_index, name_to_original)
        if corrected_name:
            return sql_query.replace(incorrect_name, corrected_name)
    
    return sql_query


def extract_sql_query(text):
    match = re.search(r"```sql\n(.*?)\n```", text, re.DOTALL)
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = re.sub(r"<think\s*/?>", "", text)
    text = text.lstrip()
    if match:
        text = match.group(1).strip()

    keywords = ['FROM', 'WHERE', 'SELECT', 'JOIN', 'INNER JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'UPDATE', 'DELETE', 'INSERT']
    for kw in keywords:
        text = re.sub(rf'\b({kw})(\S)', r'\1 \2', text, flags=re.IGNORECASE)
    
    print(text)
    return text

def format_schema_for_prompt(schema):
    formatted_schema = "Tables disponibles :\n"
    for table, columns in schema.items():
        formatted_schema += f"- {table}\n"
        formatted_schema += "  Colonnes :\n"
        for column, data_type in columns.items():
            formatted_schema += f"    - {column} ({data_type})\n"
    return formatted_schema

prompt_template = PromptTemplate(
    input_variables=["schema", "question"],
    template="""
    You are a SQL assistant. Generate **only the SQL query** without any explanation.

    🔹 **Database schema:**
    {schema}

    🔹 **User question:**
    {question}

    🎯 **Respond only with the SQL query, without any additional text.**
    """
)
sql_chain = LLMChain(llm=llm, prompt=prompt_template)

def store_query(question, sql_query):
       vector = encoder.encode([question])
       index.add(np.array(vector, dtype=np.float32))
       stored_questions.append(question)
       stored_queries.append(sql_query)

def extract_first_number(text):
    match = re.search(r'\d+', text)
    return int(match.group()) if match else None
    
def retrieve_similar_question(question):
      if len(stored_questions) == 0:
        return None 

      query_vector = encoder.encode([question])
      D, I = index.search(np.array(query_vector, dtype=np.float32), k=1)
      if D[0][0] < 0.3:
        matched_question = stored_queries[I[0][0]]
        num_q = extract_first_number(question)
        num_m = extract_first_number(matched_question)
        if num_q is not None and num_m is not None and num_q != num_m:
            return None
        return stored_queries[I[0][0]]
      return None

def find_closest_name_faiss(name, schema_index, name_to_original):
    vector = encoder.encode([name])
    D, I = schema_index.search(np.array(vector, dtype=np.float32), k=1)
    
    if D[0][0] < 0.4: 
        return name_to_original.get(list(name_to_original.keys())[I[0][0]], None)
    return None


def build_schema_index(schema):
    all_names = []
    name_to_original = {}

    for table, columns in schema.items():
        all_names.append(table)
        name_to_original[table] = table
        for column in columns.keys():
            all_names.append(column)
            name_to_original[column] = column

    vectors = encoder.encode(all_names)
    schema_index = faiss.IndexFlatL2(dimension)
    schema_index.add(np.array(vectors, dtype=np.float32))

    return schema_index, name_to_original



def ask(question, connection):
    cached_sql = retrieve_similar_question(question)
    if cached_sql:
        return {"sql_query": cached_sql, "answer": execute_sql_query(cached_sql, connection)}

    schema = get_database_schema(connection)
    schema_index, name_to_original = build_schema_index(schema)
    formatted_schema = format_schema_for_prompt(schema)

    try:
        response = sql_chain.run(schema=formatted_schema, question=question)
        sql_query = extract_sql_query(response)

        if sql_query:
            try:
                query_result = execute_sql_query(sql_query, connection)
                store_query(question, sql_query)
                return {"sql_query": sql_query, "answer": query_result}
            except Exception as e:
                if "Nom de colonne non valide" in str(e):
                    corrected_sql = correct_sql_query(sql_query, str(e), schema_index, name_to_original)
                    return {"sql_query": corrected_sql, "answer": execute_sql_query(corrected_sql)}
                return {"sql_query": None, "answer": f"Erreur SQL : {str(e)}"}
        else:
            return {"sql_query": None, "answer": "Aucune requête SQL nécessaire."}
    except Exception as e:
        return {"sql_query": None, "answer": f"Erreur avec Ollama : {str(e)}"}
