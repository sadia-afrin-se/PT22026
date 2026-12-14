# Homework 5: Containerized ML app (Sentiment Analysis)

A small machine learning web app that predicts if a piece of text is **positive** or **negative**.
It is built with **scikit-learn** and **Flask**, served by **gunicorn**, and runs in a **Docker** container.

## Model

| | |
|---|---|
| Task | Binary sentiment classification (positive / negative) |
| Features | TF-IDF of word 1-2 grams + TF-IDF of character 2-5 grams |
| Classifier | Logistic Regression (scikit-learn) |
| Training data | 3,200 sentences: the UCI *Sentiment Labelled Sentences* dataset (1,000 each from Amazon, IMDb and Yelp reviews) + 200 reviews I wrote (`data/handwritten_reviews.csv`) |
| Test accuracy | **85 %** on a stratified 20 % held-out split (640 sentences) |

The trained model is saved in `model/sentiment_model.joblib`, and its metrics are in `model/metrics.json`.
The Dockerfile also runs `train.py` during the build, so the model inside the image always matches the
scikit-learn version installed there.

Dataset citation: D. Kotzias, M. Denil, N. de Freitas, P. Smyth, *From Group to Individual Labels using Deep
Features*, KDD 2015. UCI Machine Learning Repository, CC BY 4.0.

## Files

```
homework5/
├── app.py                  Flask app: web form + REST API
├── train.py                trains and saves the model
├── requirements.txt        Python libraries (pinned versions)
├── Dockerfile
├── .dockerignore
├── data/
│   ├── uci/                UCI Sentiment Labelled Sentences (+ its readme)
│   └── handwritten_reviews.csv
├── model/
│   ├── sentiment_model.joblib   trained model
│   └── metrics.json
├── templates/index.html    web page
├── static/style.css
└── screenshots/
```

## Run with Docker

```bash
cd liz026/homework/homework5

# build the image
docker build -t sentiment-app .

# run the container and map port 5000 of the container to port 5000 of the host
docker run -d --name sentiment-app -p 5000:5000 sentiment-app

docker ps                              # list running containers
docker logs sentiment-app              # inspect the logs
docker stop sentiment-app              # stop
docker start sentiment-app             # restart
docker rm -f sentiment-app             # remove
```

Open <http://localhost:5000> in a browser, or call the REST API:

```bash
curl -X POST http://localhost:5000/api/predict \
     -H "Content-Type: application/json" \
     -d '{"text": "The staff were incredibly kind and the room was spotless"}'
# {"sentiment": "positive", "confidence": 0.793, "probabilities": {...}, "text": "..."}
```

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET / POST | web form |
| `/api/predict` | POST | JSON `{"text": "..."}` → prediction |
| `/health` | GET | health check (also used by the Docker `HEALTHCHECK`) |

## Run without Docker (optional)

```bash
pip install -r requirements.txt
python train.py
python app.py
```

## Screenshots

| File | Shows |
|---|---|
| `01_image_and_run.png` | the image, `docker run` with port mapping, and `docker ps` |
| `02_api_test.png` | REST API tests from the host with `curl` (positive, negative, invalid input) |
| `03_web_positive.png` | web interface: a positive prediction |
| `04_web_negative.png` | web interface: a negative prediction |
| `05_container_logs.png` | `docker logs` showing startup and requests |
| `06_stop_restart.png` | `docker stop`, `docker start`, and the app working after the restart |
| `07_train_in_container.png` | training the model inside the image (accuracy report) |
