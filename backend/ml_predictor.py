import torch 
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
from PIL import Image
import io
import os

FOOD_CLASSES = [
    'apple_pie','baby_back_ribs','baklava','beef_carpaccio',
    'beef_tartare','beet_salad','beignets','bibimbap','bread_pudding',
    'breakfast_burrito','bruschetta','caesar_salad','cannoli',
    'caprese_salad','carrot_cake','ceviche','cheesecake','chicken_curry',
    'chicken_quesadilla','chicken_wings','chocolate_cake','chocolate_mousse',
    'churros','clam_chowder','club_sandwich','crab_cakes','creme_brulee',
    'croque_madame','cup_cakes','deviled_eggs','donuts','dumplings',
    'edamame','eggs_benedict','escargots','falafel','filet_mignon',
    'fish_and_chips','foie_gras','french_fries','french_onion_soup',
    'french_toast','fried_calamari','fried_rice','frozen_yogurt',
    'garlic_bread','gnocchi','greek_salad','grilled_cheese_sandwich',
    'grilled_salmon','guacamole','gyoza','hamburger','hot_and_sour_soup',
    'hot_dog','huevos_rancheros','hummus','ice_cream','lasagna',
    'lobster_bisque','lobster_roll_sandwich','macaroni_and_cheese',
    'macarons','miso_soup','mussels','nachos','omelette','onion_rings',
    'oysters','pad_thai','paella','pancakes','panna_cotta','peking_duck',
    'pho','pizza','pork_chop','poutine','prime_rib','pulled_pork_sandwich',
    'ramen','ravioli','red_velvet_cake','risotto','samosa','sashimi',
    'scallops','seaweed_salad','shrimp_and_grits','spaghetti_bolognese',
    'spaghetti_carbonara','spring_rolls','steak','strawberry_shortcake',
    'sushi','tacos','takoyaki','tiramisu','tuna_tartare','waffles'
]
print("Loading image model ...")
image_classifier = pipeline("image-classification", model="nateraw/food")


# The fine-tuned DistilBERT nutrition classifier: a local copy if one is
# present (food_bert_model/, git-ignored), otherwise the published copy on
# the Hugging Face Hub (FOOD_BERT_MODEL, e.g. "your-name/food-nutrition-distilbert").
print("Loading BERT model ...")
_LOCAL_BERT = os.path.join(os.path.dirname(__file__), 'food_bert_model')
BERT_MODEL_PATH = _LOCAL_BERT if os.path.isdir(_LOCAL_BERT) else os.environ["FOOD_BERT_MODEL"]
tokenizer = AutoTokenizer.from_pretrained(BERT_MODEL_PATH)
bert_model = AutoModelForSequenceClassification.from_pretrained(BERT_MODEL_PATH)
bert_model.eval()

LABELS = ["high_protein","high_fat","high_sugar",
          "high_carbohydrate","low_calorie","high_fiber","balanced"]
id2label = {i : l for i, l in enumerate(LABELS)}

class FoodMLClassifier:
    def __init__(self):
       self.image_classifier = image_classifier
       self.tokenizer = tokenizer
       self.bert_model = bert_model
       self.id2label = id2label
       print("All models loaded!")
    
    def predict_from_image(self, image_bytes):
        img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
        results = self.image_classifier(img, top_k = 3)
        return [{"food" : r['label'].replace("_", " "), "confidence" : round(r['score'],3)} for r in results]

    def predict_category(self, food_name):
        inputs = self.tokenizer(food_name, return_tensors = 'pt', truncation = True, max_length =32, return_token_type_ids=False)
        with torch.no_grad():
            logits = self.bert_model(**inputs).logits
        prediction = logits.argmax().item()
        return self.id2label[prediction]
