#!/usr/bin/env python3
"""
Persona Generator - Gemini (Nano Banana) enabled prototype.

Outputs:
 - JSON file with persona data
 - Image file (generated via Gemini API if key present) or placeholder
 - Folium HTML map showing approximate location
"""

import os
import json
import random
import string
from datetime import datetime
from faker import Faker
from geopy.geocoders import Nominatim
import folium
from PIL import Image, ImageDraw, ImageFont
import bcrypt
from shutil import copyfile
from io import BytesIO

# env
from dotenv import load_dotenv
load_dotenv()

# Optional Gemini client (import lazily)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", None)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-image-preview")

try:
    if GEMINI_API_KEY:
        # The package name is `google-genai`, import path may vary. We attempt common import.
        from google import genai  # type: ignore
        gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    else:
        gemini_client = None
except Exception as e:
    gemini_client = None
    # we'll fallback to placeholder if import fails or key missing
    # print warning later when attempting to generate

# CONFIG
OUTPUT_DIR = "generated_personas"
IMAGE_PLACEHOLDER_SIZE = (512, 512)

fake = Faker()


# -------------------------
# Utilities
# -------------------------
def ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def generate_strong_password(length=16, use_special=True):
    if length < 8:
        length = 8
    alphabet = string.ascii_letters + string.digits
    specials = "!@#$%^&*()-_=+[]{};:,.<>?/"
    if use_special:
        alphabet += specials
    # ensure at least one lower, one upper, one digit, one special
    while True:
        pwd = ''.join(random.choice(alphabet) for _ in range(length))
        if (any(c.islower() for c in pwd) and any(c.isupper() for c in pwd)
                and any(c.isdigit() for c in pwd)
                and (not use_special or any(c in specials for c in pwd))):
            return pwd


def hash_password_bcrypt(plain):
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(plain.encode('utf-8'), salt)
    return hashed.decode('utf-8')


# -------------------------
# Geolocation
# -------------------------
def geolocate_city_country(city, country, fallback_coords=(0.0, 0.0)):
    """
    Use geopy Nominatim to resolve city, country to (lat, lon).
    Be mindful of rate limits when using public Nominatim.
    """
    try:
        geolocator = Nominatim(user_agent="persona_generator_app", timeout=10)
        query = f"{city}, {country}"
        loc = geolocator.geocode(query)
        if loc:
            return (loc.latitude, loc.longitude)
    except Exception as e:
        # fallback silently (print for debugging)
        print(f"[geolocate] warning: {e}")
    # fallback random-ish coords if geocoding fails
    return fallback_coords


# -------------------------
# Image generation via Gemini
# -------------------------
def generate_image_with_gemini(prompt: str, out_path: str, model: str = GEMINI_MODEL):
    """
    Uses Google Gemini API (Nano Banana) to generate an image from the prompt.
    Saves result to out_path.
    Note: This function expects that gemini_client (genai.Client) is available.
    """
    if gemini_client is None:
        raise RuntimeError("Gemini client not available (missing API key or package).")

    # Typical interface: models.generate_content / client.models.generate_content
    # Implementation may vary across versions of google-genai package.
    # We attempt to handle the common shape used in examples.
    try:
        response = gemini_client.models.generate_content(
            model=model,
            contents=[prompt],
            config={"response_modalities": ["Image"]}
        )
    except Exception as e:
        # try alternate method name if library differs
        try:
            response = gemini_client.generate(model=model, prompt=prompt)
        except Exception as e2:
            raise RuntimeError(f"Gemini API call failed: {e} / {e2}")

    # Extract inline image bytes from response structure (may vary)
    try:
        # Common recent shape: response.candidates[0].content.parts -> parts have inline_data.data (bytes)
        candidate = response.candidates[0]
        for part in candidate.content.parts:
            inline = getattr(part, "inline_data", None)
            if inline and getattr(inline, "data", None):
                img_bytes = inline.data
                img = Image.open(BytesIO(img_bytes))
                img.save(out_path)
                return out_path
        # Alternative shapes
        # Some variants return base64 string in response.candidates[0].content[0].image
        # Attempt to extract generically:
        # (No guarantee—user may need to adapt to their SDK version)
        # If not found, raise
    except Exception as e:
        raise RuntimeError(f"Failed to parse Gemini response: {e}")

    raise RuntimeError("No image data found in Gemini response")


# -------------------------
# Placeholder avatar
# -------------------------
def create_placeholder_avatar(full_name, out_path, size=IMAGE_PLACEHOLDER_SIZE):
    # Draw initials on a colored background
    initials = "".join([p[0].upper() for p in full_name.split()[:2]])
    img = Image.new('RGB', size, color=(random.randint(30,220), random.randint(30,220), random.randint(30,220)))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", size=int(size[0]/3))
    except Exception:
        font = ImageFont.load_default()

    w, h = draw.textsize(initials, font=font)
    draw.text(((size[0]-w)/2, (size[1]-h)/2), initials, fill="white", font=font)
    img.save(out_path)
    return out_path


# -------------------------
# Persona generation
# -------------------------
JOB_BANK = [
    "Insurance risk surveyor", "Software developer", "Teacher", "Nurse",
    "Sales representative", "Data analyst", "Journalist", "Photographer",
    "Logistics coordinator", "Research assistant", "Electrician", "Chef"
]

HOBBY_BANK = [
    "Hiking", "Football (soccer)", "Wildlife photography", "Reading about emerging markets",
    "Cycling", "Local music", "Cooking", "Gardening", "Running", "Board games"
]

BACKSTORY_TEMPLATES = [
    "{name} grew up in {hometown} before moving to {city} for work. {pronoun_subject_cap} studied {study_area} and later found work as a {job}. {pronoun_subject_cap} keeps close ties with family in {hometown}.",
    "Originally from {hometown}, {name} moved to {city} to pursue a career. After completing studies in {study_area}, {pronoun_subject} began working as a {job}. In spare time {pronoun_subject} enjoys {hobby}.",
    "{name} is a {age}-year-old {gender} living in {city}. Born and raised in {hometown}, {pronoun_subject} pursued {study_area} before entering the {job_field}. {pronoun_subject_cap} has a keen interest in {hobby}."
]


def pick_job_for_age_gender(age, gender):
    if age < 22:
        return random.choice(["Student", "Intern", "Entry-level assistant"])
    return random.choice(JOB_BANK)


def generate_persona(seed=None, target_country=None, target_city=None, with_image=False, image_path=None):
    if seed is not None:
        random.seed(seed)
        Faker.seed(seed)

    # Basic identity
    gender = random.choice(["Man", "Woman"])
    if gender == "Man":
        name = fake.name_male()
    else:
        name = fake.name_female()

    # Age sample: 18-65
    age = random.randint(18, 65)

    # Username and email
    username = (name.split()[0] + name.split()[-1] + str(random.randint(10, 99))).lower()
    email = f"{username}@{fake.free_email_domain()}"

    # Password
    password = generate_strong_password(16, use_special=True)
    password_hash = hash_password_bcrypt(password)

    # Location
    if target_country and target_city:
        city = target_city
        country = target_country
    else:
        city = fake.city()
        country = fake.country()

    coords = geolocate_city_country(city, country, fallback_coords=(float(fake.latitude()), float(fake.longitude())))

    # Job & related
    job = pick_job_for_age_gender(age, gender)
    study_area = random.choice(["statistics", "economics", "computer science", "business administration", "engineering", "biology"])
    hobbies = random.sample(HOBBY_BANK, k=3)
    interests = random.sample(["Local music", "Reading about markets", "Following international football leagues",
                               "Technology trends", "Volunteer work", "Local community events"], k=3)

    # Backstory generation
    template = random.choice(BACKSTORY_TEMPLATES)
    hometown = fake.city()
    pronoun_subject = "he" if gender == "Man" else "she"
    pronoun_subject_cap = pronoun_subject.capitalize()
    backstory = template.format(
        name=name, hometown=hometown, city=city, study_area=study_area,
        job=job, pronoun_subject=pronoun_subject, pronoun_subject_cap=pronoun_subject_cap,
        age=age, gender=gender, hobby=hobbies[0], job_field=job
    )

    # Image handling
    image_filename = None
    if with_image:
        # if user provided an image file path, copy it
        if image_path and os.path.isfile(image_path):
            ext = os.path.splitext(image_path)[1] or ".png"
            image_filename = os.path.join(OUTPUT_DIR, f"{username}_image{ext}")
            copyfile(image_path, image_filename)
        else:
            # attempt Gemini generation
            image_filename = os.path.join(OUTPUT_DIR, f"{username}_image.png")
            prompt = f"Photorealistic portrait of a {age}-year-old {gender.lower()}, named {name}. Neutral background, natural lighting, head-and-shoulders, realistic skin tone, not a public figure."
            try:
                generate_image_with_gemini(prompt, image_filename)
            except Exception as e:
                print(f"[Warning] Gemini image generation failed: {e}. Falling back to placeholder.")
                image_filename = os.path.join(OUTPUT_DIR, f"{username}_placeholder.png")
                create_placeholder_avatar(name, image_filename)

    persona = {
        "name": name,
        "age": age,
        "gender": gender,
        "username": username,
        "password_plain": password,            # for testing only
        "password_hash": password_hash,
        "job": job,
        "email": email,
        "city": city,
        "country": country,
        "coordinates": {"lat": coords[0], "lon": coords[1]},
        "backstory": backstory,
        "hobbies": hobbies,
        "interests": interests,
        "image_file": image_filename,
        "generated_at": datetime.utcnow().isoformat() + "Z"
    }

    return persona


# -------------------------
# Map generation (folium)
# -------------------------
def create_map_html(lat, lon, title, out_html_path):
    try:
        m = folium.Map(location=[lat, lon], zoom_start=10)
        folium.Marker([lat, lon], tooltip=title).add_to(m)
        m.save(out_html_path)
    except Exception as e:
        print(f"[map] warning: {e}")
    return out_html_path


# -------------------------
# Saving & CLI
# -------------------------
def save_persona(persona):
    ensure_output_dir()
    base = persona["username"]
    json_path = os.path.join(OUTPUT_DIR, f"{base}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(persona, f, indent=2, ensure_ascii=False)
    # create map
    lat = persona["coordinates"]["lat"]
    lon = persona["coordinates"]["lon"]
    map_html = os.path.join(OUTPUT_DIR, f"{base}_map.html")
    create_map_html(lat, lon, persona["name"], map_html)
    return json_path, map_html


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Persona Generator (Gemini-enabled)")
    parser.add_argument("--count", type=int, default=1, help="how many personas to generate")
    parser.add_argument("--country", type=str, default=None, help="prefer country")
    parser.add_argument("--city", type=str, default=None, help="prefer city")
    parser.add_argument("--with-image", action="store_true", help="generate or include an image (Gemini if available)")
    parser.add_argument("--image-path", type=str, default=None, help="path to a user-supplied image to attach")
    parser.add_argument("--seed", type=int, default=None, help="random seed (optional)")
    args = parser.parse_args()

    if args.with_image and GEMINI_API_KEY and gemini_client is None:
        print("[Warning] GEMINI_API_KEY present but Gemini client import failed or SDK incompatible. Falling back to placeholders if generation fails.")

    results = []
    for i in range(args.count):
        persona = generate_persona(seed=args.seed, target_country=args.country, target_city=args.city, with_image=args.with_image, image_path=args.image_path)
        json_path, map_html = save_persona(persona)
        print(f"Generated: {persona['username']} -> {json_path} (map: {map_html})")
        results.append({"username": persona["username"], "json": json_path, "map": map_html})
    print("Done.")

if __name__ == "__main__":
    main()