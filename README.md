# AI Customer Support Agent

## Requirements

- Python 3.9+
- The following environment variables must be configured in a `.env` file at the root of the project:
  - `GOOGLE_API_KEY`
  - `SARVAM_API_KEY`
  - `HUGGINGFACEHUB_ACCESS_TOKEN`
  - `MISTRAL_API_KEY`
  - `TAVILY_API_KEY`
  - `SUPABASE_URL`
  - `SUPABASE_KEY`

To install the required Python dependencies, run:
```bash
pip install -r requirements.txt
```

## Dataset Initialization

You need to load the initial dataset into your database before using the agent fully:
1. Download the dataset from this [Google Drive Link](https://drive.google.com/drive/folders/1O7a84oeTZ5AjvkGr5mo02GBJCzRu7nMm?usp=drive_link).
2. Because the `user_id` fields in the dataset are intentionally left blank, you must first create an account (sign up) via the UI.
3. Once logged in, obtain your user UUID (which acts as your email UUID/Identifier) and manually update the dataset rows to replace the blank `user_id` fields with your specific UUID before importing the data.

## How to Use

1. **Start the backend server:**
   Run the following command in your terminal to start the FastAPI server:
   ```bash
   uvicorn app.main:app --reload
   ```

2. **Access the user interface:**
   Once the backend server is running, the frontend UI is served automatically by the backend. Open your web browser and navigate to:
   ```
   http://127.0.0.1:8000/
   ```
   This will automatically redirect you to the user interface where you can interact with the support agent.

3. **Authentication:**
   You can sign up and log in via the UI to maintain your conversation history. Remember to use your UUID from this step to populate your dataset.
