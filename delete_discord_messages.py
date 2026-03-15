import requests
import time
import sys

# --- CONFIGURATION ---
# Vous devez remplir ces informations pour que le script fonctionne.
AUTH_TOKEN = " "

# Spécifiez soit CHANNEL_ID (ID du salon DM), soit TARGET_USER_ID (ID de la personne).
# Si les deux sont remplis, CHANNEL_ID sera utilisé en priorité.
CHANNEL_ID = " " 
TARGET_USER_ID = " " 
# ---------------------

BASE_URL = "https://discord.com/api/v9"
HEADERS = {
    "Authorization": AUTH_TOKEN,
    "Content-Type": "application/json"
}

def get_dm_channel_id(user_id):
    """Récupère l'ID du channel DM avec un utilisateur spécifique."""
    url = f"{BASE_URL}/users/@me/channels"
    payload = {"recipient_id": user_id}
    response = requests.post(url, headers=HEADERS, json=payload)
    if response.status_code == 200:
        return response.json()["id"]
    else:
        print(f"Erreur lors de la récupération du channel DM pour l'utilisateur {user_id} : {response.status_code}")
        print(response.text)
        return None

def get_my_id():
    """Récupère l'ID de l'utilisateur actuel à partir du token."""
    response = requests.get(f"{BASE_URL}/users/@me", headers=HEADERS)
    if response.status_code == 200:
        return response.json()["id"]
    else:
        print(f"Erreur lors de la récupération de votre ID : {response.status_code}")
        print(response.text)
        sys.exit(1)

def get_messages(channel_id, before_id=None):
    """Récupère jusqu'à 100 messages d'un channel, éventuellement avant un certain ID."""
    url = f"{BASE_URL}/channels/{channel_id}/messages?limit=100"
    if before_id:
        url += f"&before={before_id}"
    
    response = requests.get(url, headers=HEADERS)
    if response.status_code == 200:
        return response.json()
    elif response.status_code == 429: # Rate limit
        retry_after = response.json().get("retry_after", 1)
        print(f"Limite de débit atteinte (Rate limit). Attente de {retry_after} secondes...")
        time.sleep(retry_after)
        return get_messages(channel_id, before_id)
    else:
        print(f"Erreur lors de la récupération des messages : {response.status_code}")
        return []

def delete_message(channel_id, message_id):
    """Supprime un message spécifique."""
    url = f"{BASE_URL}/channels/{channel_id}/messages/{message_id}"
    response = requests.delete(url, headers=HEADERS)
    
    if response.status_code == 204:
        return True
    elif response.status_code == 429: # Rate limit
        retry_after = response.json().get("retry_after", 1)
        print(f"Limite de débit atteinte pour la suppression. Attente de {retry_after} secondes...")
        time.sleep(retry_after)
        return delete_message(channel_id, message_id)
    elif response.status_code == 403:
        print(f"Erreur 403 : Permission refusée pour supprimer le message {message_id}.")
        return False
    else:
        print(f"Erreur lors de la suppression du message {message_id} : {response.status_code}")
        return False

def main():
    if AUTH_TOKEN == "VOTRE_TOKEN_ICI" or (not CHANNEL_ID and not TARGET_USER_ID):
        print("Erreur : Veuillez configurer AUTH_TOKEN et soit CHANNEL_ID soit TARGET_USER_ID.")
        return

    print("Récupération de votre ID utilisateur...")
    my_id = get_my_id()
    print(f"Connecté en tant qu'utilisateur ID : {my_id}")

    current_channel_id = CHANNEL_ID
    if not current_channel_id:
        print(f"Récupération de l'ID du channel DM pour l'utilisateur {TARGET_USER_ID}...")
        current_channel_id = get_dm_channel_id(TARGET_USER_ID)
        if not current_channel_id:
            return

    total_deleted = 0
    last_message_id = None
    
    print(f"Début de la suppression des messages dans le channel {current_channel_id}...")

    while True:
        messages = get_messages(current_channel_id, last_message_id)
        if not messages:
            print("Plus de messages trouvés ou fin de l'historique.")
            break

        my_messages = [m for m in messages if m["author"]["id"] == my_id]
        
        for msg in my_messages:
            msg_id = msg["id"]
            if delete_message(current_channel_id, msg_id):
                total_deleted += 1
                print(f"[{total_deleted}] Message supprimé : {msg['content'][:30]}...")
                # Délai court entre les suppressions pour éviter les rate limits agressifs
                time.sleep(0.5) 
        
        # Pour la pagination, on prend l'ID du dernier message du lot de 100
        last_message_id = messages[-1]["id"]
        print(f"Passage au lot suivant (avant le message {last_message_id})...")

    print("-" * 30)
    print(f"Terminé ! Total de messages supprimés : {total_deleted}")

if __name__ == "__main__":
    main()
