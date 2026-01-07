## Install Blink AI API server

### Step 1: Install MongoDB

Install and run mongodb locally using instructions in [mongodb-local-install.md](mongodb-local-install.md)

### Step 2: Install required dependencies

Create a virtual environment

`python3 -m venv .venv`

Install dependencies from `requirements.txt`

`pip install -r requirements.txt`

### Step 3: Update the openai api key and start the server

Update the `OPEN_AI_DEFAULT_API_KEY` constant in [start_server.sh](start_server.sh) with your openai api key and start the server with:

`sh start_server.sh`

## Testing

Use the Postman API collection [Blink AI APIs](https://solar-comet-297885.postman.co/workspace/Personal-Workspace~b2495a7a-358b-4cf1-992f-13ac18229e82/collection/7383589-7b1cb5c4-87c4-49e5-a1b7-fe4679eecbc6?action=share&creator=7383589)

### Add default patient details to DB (First time only)

From the postman api collection, execute the **Add Patient Details** request, this will insert a default patient into the system.

### Word and Sentence predictions

Use the **Predict Next Words V2** and **Predict Next Sentences V2** requests to test the word and sentence predictions respectively.