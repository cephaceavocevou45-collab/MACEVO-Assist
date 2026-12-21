"""Small, locally trained PyTorch intent model (French MVP corpus)."""
import re
import unicodedata
from functools import lru_cache

LABELS = ("availability", "price", "hours", "delivery", "greeting", "other")
LABEL_NAMES = {
    "availability": "Disponibilité", "price": "Prix", "hours": "Horaires",
    "delivery": "Livraison", "greeting": "Salutation", "other": "Autre demande",
}
EXAMPLES = {
    "availability": [
        "vous avez encore ce produit", "est ce disponible", "il reste du jus",
        "avez vous du bissap", "le produit est il en stock", "je peux commander",
        "cette reference est disponible", "vous avez des articles", "disponibilite du produit",
        "je cherche un panier", "est ce que vous avez", "il y en a encore",
    ],
    "price": [
        "combien ca coute", "quel est le prix", "c est combien", "prix du produit",
        "tarif du jus", "combien pour le panier", "vos tarifs", "quel prix pour commander",
        "cout de la livraison", "ca revient a combien", "combien dois je payer",
        "donnez moi le montant",
    ],
    "hours": [
        "quels sont vos horaires", "vous fermez a quelle heure", "etes vous ouvert",
        "heure d ouverture", "ouvert aujourd hui", "a quelle heure vous ouvrez",
        "jours d ouverture", "vous etes ouverts samedi", "horaire du magasin",
        "vous fermez quand", "quel jour etes vous ouverts", "vos heures de service",
    ],
    "delivery": [
        "est ce que vous livrez", "livraison a akpakpa", "vous pouvez livrer chez moi",
        "frais de livraison", "livrez vous a cotonou", "je veux une livraison",
        "ou livrez vous", "commander avec livraison", "livraison disponible",
        "livrez a calavi", "quels sont les delais de livraison", "livrez a domicile",
    ],
    "greeting": [
        "bonjour", "bonsoir", "salut", "bonsoir comment allez vous", "hello",
        "bjr", "coucou", "bonne journee", "bonsoir madame", "bonjour je voudrais un renseignement",
        "salutations", "bonjour monsieur",
    ],
    "other": [
        "je veux parler a quelqu un", "comment faire une reclamation", "avez vous un autre service",
        "je ne comprends pas", "merci beaucoup", "ou se trouve votre boutique",
        "pouvez vous me rappeler", "je souhaite un renseignement", "question sur ma commande",
        "autre chose", "je voudrais parler au responsable", "aidez moi s il vous plait",
    ],
}

def tokens(text):
    normalized = unicodedata.normalize("NFKD", text.lower())
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    return re.findall(r"[a-z0-9]+", normalized)

class IntentModel:
    def __init__(self):
        import torch
        from torch import nn
        torch.manual_seed(17)
        self.torch = torch
        self.vocab = sorted({word for samples in EXAMPLES.values() for sample in samples for word in tokens(sample)})
        self.index = {word: position for position, word in enumerate(self.vocab)}
        x, y = [], []
        for label_id, label in enumerate(LABELS):
            for sample in EXAMPLES[label]:
                x.append(self.vector(sample))
                y.append(label_id)
        train_x = torch.tensor(x, dtype=torch.float32)
        train_y = torch.tensor(y, dtype=torch.long)
        self.net = nn.Sequential(nn.Linear(len(self.vocab), 48), nn.ReLU(), nn.Dropout(.08), nn.Linear(48, len(LABELS)))
        optimizer = torch.optim.AdamW(self.net.parameters(), lr=.018, weight_decay=.002)
        loss_fn = nn.CrossEntropyLoss()
        self.net.train()
        for _ in range(220):
            optimizer.zero_grad()
            loss = loss_fn(self.net(train_x), train_y)
            loss.backward()
            optimizer.step()
        self.net.eval()

    def vector(self, text):
        vector = [0.0] * len(self.vocab)
        for word in tokens(text):
            if word in self.index:
                vector[self.index[word]] += 1
        scale = max(sum(vector), 1.0)
        return [value / scale for value in vector]

    def predict(self, text):
        torch = self.torch
        if not any(word in self.index for word in tokens(text)):
            return {"label": "other", "name": LABEL_NAMES["other"], "score": 0.0}
        with torch.no_grad():
            probabilities = torch.softmax(self.net(torch.tensor([self.vector(text)], dtype=torch.float32)), dim=1)[0]
            confidence, index = torch.max(probabilities, dim=0)
        score = float(confidence)
        label = LABELS[int(index)] if score >= .40 else "other"
        return {"label": label, "name": LABEL_NAMES[label], "score": round(score, 3)}

@lru_cache(maxsize=1)
def get_intent_model():
    return IntentModel()
