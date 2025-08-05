import requests
from bs4 import BeautifulSoup
import os
from dotenv import load_dotenv
import uuid

load_dotenv()
gigachat_client_id = os.getenv("GIGACHAT_CLIENT_ID")
gigachat_auth_token = os.getenv("GIGACHAT_AUTH_TOKEN")
gigachat_scope = os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS")


def get_gigachat_access_token():
    url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "RqUID": str(uuid.uuid4()),
        "Authorization": f"Bearer {gigachat_auth_token}"
    }
    data = {
        "scope": gigachat_scope
    }
    try:
        response = requests.post(url, headers=headers, data=data, verify=False)
        response.raise_for_status()
        token_info = response.json()
        return token_info.get("access_token")
    except requests.exceptions.RequestException as e:
        print(f"Ошибка при получении токена GigaChat: {e}")
        return None


def fetch_article_text(url):
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        paragraphs = soup.find_all('p')
        article_text = ' '.join([p.get_text() for p in paragraphs])
        if len(article_text) < 500:
            print("Предупреждение: Извлечённый текст очень короткий. Возможно, нужна более точная логика парсинга.")
        return article_text
    except requests.exceptions.RequestException as e:
        print(f"Ошибка при загрузке страницы: {e}")
        return None
    except Exception as e:
        print(f"Произошла ошибка: {e}")
        return None


def summarize_text_with_gigachat(text, access_token, mode="обычно"):
    if not text or not access_token:
        return "Не удалось получить текст или токен для резюмирования."
    if mode == "кратко":
        prompt = f"Сделай очень краткое резюме следующей статьи. Выдели 1-2 ключевых пункта. Текст статьи:\n\n{text}"
    elif mode == "подробно":
        prompt = f"Сделай подробное резюме следующей статьи. Выдели 5-6 ключевых пунктов и дай больше деталей по каждому. Текст статьи:\n\n{text}"
    else:
        prompt = f"Сделай краткое резюме следующей статьи. Выдели 3-4 ключевых пункта. Текст статьи:\n\n{text}"
    url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "GigaChat:latest",
        "messages": [
            {
                "role": "system",
                "content": "Ты — полезный ассистент, который делает краткие и понятные резюме текстов."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.7,
        "top_p": 0.9
    }
    try:
        response = requests.post(url, headers=headers, json=data, verify=False)
        response.raise_for_status()
        result = response.json()
        summary = result['choices'][0]['message']['content'].strip()
        return summary
    except requests.exceptions.RequestException as e:
        print(f"Ошибка при работе с GigaChat API: {e}")
        return None


if __name__ == "__main__":
    url = input("URL: ")
    mode_choice = input("(кратко/обычно/подробно): ")
    print("\nЗагрузка и обработка статьи...")
    article_text = fetch_article_text(url)
    if article_text:
        print("get token")
        gigachat_access_token = get_gigachat_access_token()
        if gigachat_access_token:
            print("+token")
            summary = summarize_text_with_gigachat(article_text, gigachat_access_token, mode=mode_choice)
            if summary:
                print("\n--- Резюме статьи ---")
                print(summary)
                print("----------------------")
        else:
            print("no token")
    else:
        print("no url")