import os
import random
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Tajni ključ uzima iz okruženja (Render) ili koristi podrazumevani za lokalni rad
app.secret_key = os.environ.get('SECRET_KEY', 'super_tajni_gejmerski_kljuc_pro_2026')

# Render daje URL koji počinje sa 'postgres://', ali SQLAlchemy traži 'postgresql://'
db_url = os.environ.get('DATABASE_URL', 'sqlite:///database.db')
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- MODELI U BAZI ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    high_score = db.Column(db.Integer, default=0) # Poeni korisnika
    referred_by = db.Column(db.String(50), nullable=True) # Ko ga je pozvao

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- BAZA REČI ---
RECI_BAZA = [
    # Tehnologija & Programiranje
    {"rec": "FLASK", "trag": "Popularan Python framework za veb"},
    {"rec": "PYTHON", "trag": "Programski jezik i opasna zmija"},
    {"rec": "DATABASE", "trag": "Mesto gde čuvamo sve podatke"},
    {"rec": "ALGORITAM", "trag": "Niz koraka za rešavanje problema"},
    {"rec": "PROCESOR", "trag": "Mozak svakog računara"},
    {"rec": "MEMORIJA", "trag": "Mesto gde kompjuter pamti podatke"},
    {"rec": "INTERNET", "trag": "Mreža koja povezuje ceo svet"},
    {"rec": "SERVER", "trag": "Računar koji opslužuje veb sajtove"},
    {"rec": "PROGRAMER", "trag": "Osoba koja piše kod i pije kafu"},
    {"rec": "TASTATURA", "trag": "Glavni alat za unos teksta"},
    {"rec": "MONITOR", "trag": "Ekran na kom gledaš ovaj tekst"},
    {"rec": "PIKSEL", "trag": "Najmanja jedinica digitalne slike"},
    {"rec": "HAKER", "trag": "Stručnjak za bezbednost ili provale u sisteme"},

    # Balkan & Kultura & Hrana
    {"rec": "BALKAN", "trag": "Regija u kojoj živiš i gde je uvek veselo"},
    {"rec": "GOLF2", "trag": "Legendarni automobil koji nikad ne umire"},
    {"rec": "ROSTILJ", "trag": "Nezaobilazan element svakog vikenda"},
    {"rec": "SARMA", "trag": "Kraljica svake zimske trpeze"},
    {"rec": "RAKIJA", "trag": "Tradicionalno piće i lek za sve"},
    {"rec": "CEVAPI", "trag": "Omiljeni specijalitet sa lukom i kajmakom"},
    {"rec": "PROMAJA", "trag": "Najveći nevidljivi neprijatelj na Balkanu"},
    {"rec": "SUTRA", "trag": "Dan kada svi počinjemo da učimo i treniramo"},
    {"rec": "BABA", "trag": "Osoba koja uvek misli da si gladan"},
    {"rec": "KAFANA", "trag": "Mesto gde se pišu najlepše priče"},
    {"rec": "AJVAR", "trag": "Srpski kavijar od crvenih paprika"},
    {"rec": "GIBANICA", "trag": "Pita sa sirom bez koje nema doručka"},

    # Zabava & Opšti pojmovi
    {"rec": "BITKOIN", "trag": "Digitalno zlato o kom svi pričaju"},
    {"rec": "FUDBAL", "trag": "Najvažnija sporedna stvar na svetu"},
    {"rec": "KOŠARKA", "trag": "Sport u kom su naši momci u samom vrhu"},
    {"rec": "GEJMER", "trag": "Osoba koja provodi sate uz igrice"},
    {"rec": "POBEDA", "trag": "Cilj svakog takmičenja i meča"},
    {"rec": "DIJAMANT", "trag": "Najtvrđi mineral u prirodi"},
    {"rec": "LEGENDA", "trag": "Priča o slavnim ljudima i događajima"}
]

# Generisanje kombinacija
PRIDEVI = ["VELIKI", "MALI", "BRZI", "ZLATNI", "TAJNI", "STARI", "MOĆNI", "LUDI", "PAMETNI", "DIVLJI"]
IMENICE = ["SVET", "OGANJ", "SOKO", "JUNAK", "KOSMOS", "SIMBOL", "ZNAK", "TALAS", "IZVOR", "GRAD"]

for p in PRIDEVI:
    for i in IMENICE:
        RECI_BAZA.append({"rec": p + i, "trag": f"Kosmička reč: {p.lower()} {i.lower()}"})

def nova_rec():
    izabrana = random.choice(RECI_BAZA)
    session['rec'] = izabrana['rec']
    session['trag'] = izabrana['trag']
    session['pogodjena_slova'] = []
    session['zivoti'] = 6

# --- AUTENTIKACIJA & REFERRAL ---

@app.route('/register', methods=['GET', 'POST'])
def register():
    ref_by = request.args.get('ref')
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        referred_by_user = request.form.get('referred_by')

        if User.query.filter_by(username=username).first():
            flash('Korisničko ime je zauzeto!', 'error')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('Email adresa se već koristi!', 'error')
            return redirect(url_for('register'))

        hashed_pw = generate_password_hash(password, method='scrypt')
        
        # Ako je poslat ref, dodajemo 1000 poena (10 RSD) onome ko ga je pozvao
        if referred_by_user:
            referrer = User.query.filter_by(username=referred_by_user).first()
            if referrer:
                referrer.high_score += 1000
                db.session.commit()

        new_user = User(username=username, email=email, password=hashed_pw, referred_by=referred_by_user)
        db.session.add(new_user)
        db.session.commit()

        flash('Nalog uspešno kreiran! Možete se prijaviti.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html', ref=ref_by)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            session['trenutni_skor'] = 0
            nova_rec()
            return redirect(url_for('index'))
        else:
            flash('Pogrešno korisničko ime ili lozinka!', 'error')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect(url_for('login'))

# --- GLAVNA IGRICA ---

@app.route('/', methods=['GET', 'POST'])
@login_required
def index():
    if 'rec' not in session:
        nova_rec()
        session['trenutni_skor'] = 0

    poruka = ""
    status = "u_toku"

    if request.method == 'POST':
        akcija = request.form.get('akcija')

        if akcija == 'nova_igra':
            nova_rec()
            return redirect(url_for('index'))

        slovo = request.form.get('slovo', '').upper()

        if slovo and len(slovo) == 1 and slovo.isalpha():
            if slovo in session['pogodjena_slova']:
                poruka = f"Slovo '{slovo}' je već odigrano!"
            else:
                pogodjena = session['pogodjena_slova']
                pogodjena.append(slovo)
                session['pogodjena_slova'] = pogodjena

                if slovo in session['rec']:
                    poruka = "Tačno slovo! 🎉"
                else:
                    session['zivoti'] -= 1
                    poruka = "Pogrešno slovo! ❌"

    trazena_rec = session['rec']
    prikazana_rec = ""
    sve_pogodjene = True

    for slovo in trazena_rec:
        if slovo in session['pogodjena_slova']:
            prikazana_rec += slovo + " "
        else:
            prikazana_rec += "_ "
            sve_pogodjene = False

    if sve_pogodjene:
        status = "pobeda"
        session['trenutni_skor'] += 20
        poruka = "Bravo! Pogodio/la si reč i osvojio/la 20 poena! 🏆"

        current_user.high_score += 20
        db.session.commit()

    elif session['zivoti'] <= 0:
        status = "poraz"
        poruka = f"Kraj igre! Tražena reč je bila: {trazena_rec} 💀"
        session['trenutni_skor'] = 0

    rsd_iznos = round(current_user.high_score * 0.01, 2)
    ref_link = request.host_url + "register?ref=" + current_user.username

    return render_template(
        'index.html',
        prikazana_rec=prikazana_rec.strip(),
        trag=session['trag'],
        zivoti=session['zivoti'],
        skor=session.get('trenutni_skor', 0),
        pogodjena_slova=session['pogodjena_slova'],
        poruka=poruka,
        status=status,
        rsd_iznos=rsd_iznos,
        ref_link=ref_link
    )

@app.route('/nova-rec')
@login_required
def sledeca_rec():
    nova_rec()
    return redirect(url_for('index'))

@app.route('/scoreboard')
def scoreboard():
    top_igraci = User.query.order_by(User.high_score.desc()).limit(10).all()
    return render_template('scoreboard.html', igraci=top_igraci)

@app.route('/about')
def about():
    return render_template('about.html')

# --- KREIRANJE TABELA U BAZI AUTOMATSKI ---
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)