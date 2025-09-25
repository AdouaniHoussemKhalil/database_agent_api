Database Agent API

Database Agent API is a Python FastAPI application that provides a back-end for the Database Agent Web interface. It handles natural language questions, executes queries on a database, and interacts with a local LLM model (via Ollama) to generate answers.

*Features

Handle natural language queries and return answers.

Execute SQL queries on a SQLite database (currently).

Integrates with Ollama to run a local LLM model for answering questions.

Provides endpoints for database management, queries, and agent responses.

*Requirements

Python 3.10+

SQLite (or any database configured in your .env)

Ollama
 installed locally

Optional: Docker (if using containerized deployment)

*Getting Started

1.Clone the repo
 git clone url

2.Find and open project(database_agent_web)

3.Create a virtual environment and activate it
 python -m venv venv
 source venv/bin/activate  # On Windows: venv\Scripts\activate

4.Install dependencies

  pip install -r requirements.txt


5.Configure environment variables
  Create a .env file in the root directory with the following example content:

  Replace DATABASE_URL= (yours)
  Replace OLLAMA_MODEL= (your model)

6.Run the API locally
 
 uvicorn main:app --reload


Notes

Currently, SQLite is used for simplicity, but other databases (like SQL Server) can be configured later.

Ensure Ollama and the specified LLM model are installed and accessible.

The API must run locally before using the Web front-end.