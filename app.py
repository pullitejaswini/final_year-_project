from flask import Flask, render_template, redirect, request, url_for, session, jsonify, send_file
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding
from datetime import datetime
import numpy as np
import mysql.connector, base64, cv2, random, os


app = Flask(__name__)
app.config['SECRET_KEY'] = 'chat'


mydb = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    port="3306",
    database='chat'
)

mycursor = mydb.cursor()
mycursor.execute("SET GLOBAL max_allowed_packet=67108864")  # 64MB

def executionquery(query,values):
    mycursor.execute(query,values)
    mydb.commit()
    return

def retrivequery1(query,values):
    mycursor.execute(query,values)
    data = mycursor.fetchall()
    return data

def retrivequery2(query):
    mycursor.execute(query)
    data = mycursor.fetchall()
    return data



@app.route('/')
def index():
    return render_template('index.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/register', methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form['name']
        email = request.form['email']
        mobile = request.form['mobile']
        address = request.form['address']
        password = request.form['password']
        c_password = request.form['c_password']
        file = request.files['file']

        if password == c_password:
            query = "SELECT * FROM users"
            users_data = retrivequery2(query)

            email_data_list = []
            for user_data in users_data:
                    email_data_list.append(user_data[2])

            if email not in email_data_list:
                name_data_list = []
                for user_data in users_data:
                    name_data_list.append(user_data[2])

                if name not in name_data_list:
                    img_data = file.read()
                    query = "INSERT INTO users (name, email, mobile, address, password, image) VALUES (%s, %s, %s, %s, %s, %s)"
                    values = (name, email, mobile, address, password, img_data)
                    executionquery(query, values)

                    return render_template('login.html', message="Successfully Registered!")
                return render_template('register.html', message="This User Name is already exists!")
            return render_template('register.html', message="This email ID is already exists!")
        return render_template('register.html', message="Conform password is not match!")
    return render_template('register.html')



@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form['email']
        password = request.form['password']
        
        query = "SELECT email FROM users"
        email_data = retrivequery2(query)
        email_data_list = []
        for i in email_data:
            email_data_list.append(i[0])

        if email in email_data_list:
            query = "SELECT * FROM users WHERE email = %s"
            values = (email,)
            user_data = retrivequery1(query, values)

            if password == user_data[0][5]:
                session['user_id'] = user_data[0][0]
                session['user_name'] = user_data[0][1]
                session['user_email'] = user_data[0][2]

                return redirect("/home")
            return render_template('login.html', message= "Invalid Password!!")
        return render_template('login.html', message= "This email ID does not exist!")
    return render_template('login.html')



@app.route('/home')
def home():
    return render_template('home.html')



@app.route('/search', methods=['GET', 'POST'])
def search():
    user_name = session["user_name"]
    if request.method == "POST":
        name = request.form["name"]
        query = "SELECT id, name, image FROM users WHERE name = %s"
        values = (name, )
        user_data = retrivequery1(query, values)

        if user_data:
            if user_data[0][2]:  
                image_data = base64.b64encode(user_data[0][2]).decode('utf-8')
                user_data[0] = list(user_data[0])
                user_data[0][2] = image_data
            return render_template('search.html', data = user_data)
        return render_template('search.html', data = 1)
    
    query = "SELECT id, name, image FROM users WHERE name != %s"
    values = (user_name,)
    data = retrivequery1(query, values)

    processed_data = []

    if data:
        for user_data in data:
            user_data = list(user_data)
            if user_data[2]:
                image_data = base64.b64encode(user_data[2]).decode('utf-8')
                user_data[2] = image_data
            processed_data.append(user_data)
    return render_template('search.html', data = processed_data)



@app.route('/autocomplete', methods=['GET'])
def autocomplete():
    user_name = session["user_name"]
    search_query = request.args.get('query', '')

    if not search_query:
        return jsonify(suggestions=[])

    query = "SELECT name FROM users WHERE name LIKE %s AND name != %s"
    values = (f"%{search_query}%", user_name)
    users_data = retrivequery1(query, values)
    suggestions = [row[0] for row in users_data]
    return jsonify(suggestions=suggestions)



@app.route('/send_request/<id>')
def send_request(id):
    receiver_id = int(id)
    sender_id = int(session.get('user_id'))
    user_name = session["user_name"]

    query = "SELECT id, name, image FROM users WHERE name != %s"
    values = (user_name, )
    data = retrivequery1(query, values)
    processed_data = []

    if data:
        for user_data in data:
            user_data = list(user_data)
            if user_data[2]:
                image_data = base64.b64encode(user_data[2]).decode('utf-8')
                user_data[2] = image_data
            processed_data.append(user_data)

    if receiver_id == sender_id:
        return render_template('search.html', message="Cannot send a request to yourself!", data = processed_data)
    
    query = "SELECT * FROM friends WHERE (sender_id = %s AND receiver_id = %s) OR (sender_id = %s AND receiver_id = %s)"
    values = (receiver_id, sender_id, sender_id, receiver_id)
    friend_data = retrivequery1(query, values)
    if friend_data:
        return render_template('search.html', message="Request already sent!", data=processed_data)
    
    query = "SELECT * FROM friend_requests WHERE sender_id = %s AND receiver_id = %s"
    values = (sender_id, receiver_id)
    request_data = retrivequery1(query, values)
    if request_data:
        return render_template('search.html', message="Request already sent!", data=processed_data)
    
    query = "SELECT * FROM friend_requests WHERE sender_id = %s AND receiver_id = %s"
    values = (receiver_id, sender_id)
    request_data = retrivequery1(query, values)
    if request_data:
        return render_template('search.html', message="This user was already send a request! just accept that!!", data = processed_data)

    query = "INSERT INTO friend_requests (sender_id, receiver_id) VALUES (%s, %s)"
    values = (sender_id, receiver_id)
    executionquery(query, values)

    return render_template('search.html', message="Request sent successfully!", data = processed_data)



@app.route('/requests')
def requests():
    receiver_id = int(session['user_id'])
    query = "SELECT * FROM users WHERE id IN (SELECT sender_id FROM friend_requests WHERE receiver_id = %s)"
    values = (receiver_id,)
    data = retrivequery1(query, values)
    processed_data = []

    if data:
        for user_data in data:
            user_data = list(user_data)
            if user_data[6]:
                image_data = base64.b64encode(user_data[6]).decode('utf-8')
                user_data[6] = image_data
            processed_data.append(user_data)
    return render_template('requests.html', data = processed_data)



@app.route('/accept_request/<id>')
def accept_request(id):
    sender_id = id
    receiver_id = session["user_id"]
    query = "INSERT INTO friends (sender_id, receiver_id) VALUES (%s, %s)"
    values = (sender_id, receiver_id)
    executionquery(query, values)
    return redirect(url_for('reject_request', id = id))



@app.route('/reject_request/<id>')
def reject_request(id):
    sender_id = id
    receiver_id = session["user_id"]
    query = "DELETE FROM friend_requests WHERE sender_id = %s AND receiver_id = %s"
    values = (sender_id, receiver_id)
    executionquery(query, values)
    return redirect("/requests")




@app.route('/chat1', methods=["GET", "POST"])
def chat1():
    user_id = session["user_id"]

    query = """
    SELECT * FROM users 
    WHERE id IN (
        SELECT sender_id FROM friends WHERE receiver_id = %s
        UNION
        SELECT receiver_id FROM friends WHERE sender_id = %s
    )
    """
    values = (user_id, user_id)
    data = retrivequery1(query, values)
    processed_data = []

    if data:
        for user_data in data:
            user_data = list(user_data)
            if user_data[6]:
                image_data = base64.b64encode(user_data[6]).decode('utf-8')
                user_data[6] = image_data
            processed_data.append(user_data)

    return render_template('chat1.html', data = processed_data)



def chat_data_func(sender_id, receiver_id):
    query = "SELECT * FROM chats WHERE (sender_id = %s AND receiver_id = %s) OR (sender_id = %s AND receiver_id = %s) ORDER BY sent_time DESC"
    values = (receiver_id, sender_id, sender_id, receiver_id)
    chat_data = retrivequery1(query, values)

    chat_data_with_image = []
    for data in chat_data:
        image_path = data[5]

        if os.path.exists(image_path):
            with open(image_path, "rb") as image_file:
                image_base64 = base64.b64encode(image_file.read()).decode('utf-8')
            chat_data_with_image.append((data[0], data[1], data[2], data[3], data[4], image_base64, data[6], data[7], data[8]))
        else:
            chat_data_with_image.append((data[0], data[1], data[2], data[3], data[4], False, data[6], data[7], data[8]))

    query = "SELECT name FROM users WHERE id = %s"
    values = (sender_id,)
    sender_name = retrivequery1(query, values)[0][0]

    query = "SELECT name FROM users WHERE id = %s"
    values = (receiver_id,)
    receiver_name = retrivequery1(query, values)[0][0]
    return sender_id, sender_name, receiver_id, receiver_name, chat_data_with_image



@app.route('/chat2/<int:id>', methods=["GET", "POST"])
def chat2(id):
    receiver_id = id
    sender_id = session["user_id"]

    sender_id, sender_name, receiver_id, receiver_name, chat_data_with_image = chat_data_func(sender_id, receiver_id)
    return render_template('chat2.html', 
                           datas=chat_data_with_image, 
                           sender_id=sender_id, 
                           receiver_id=receiver_id,
                           sender_name=sender_name, 
                           receiver_name=receiver_name)




@app.route('/chat/<id>', methods=['GET', 'POST'])
def chat(id):
    receiver_id = id
    sender_id = session["user_id"]
    
    if request.method == "POST":
        now = datetime.now()
        msg = request.form["msg"]

        # Encryption function
        def encrypt_text(text, key):
            backend = default_backend()
            cipher = Cipher(algorithms.AES(key), modes.CBC(b'16bytesivhereeee'), backend=backend)
            encryptor = cipher.encryptor()
            padder = padding.PKCS7(128).padder()
            padded_text = padder.update(text.encode()) + padder.finalize()
            encrypted_text = encryptor.update(padded_text) + encryptor.finalize()
            return encrypted_text

        # Random image and watermark generation
        def generate_random_image(height, width):
            return np.random.randint(0, 256, (height, width, 3), dtype=np.uint8)
        
        def generate_watermark(height, width):
            watermark = np.random.randint(0, 2, (height, width), dtype=np.uint8)
            return watermark

        # Embedding text and watermark in image
        def embed_text_in_image(image, encrypted_text):
            binary_text = ''.join(format(byte, '08b') for byte in encrypted_text)
            flat_image = image.flatten()
            for i in range(len(binary_text)):
                flat_image[i] = (flat_image[i] & ~1) | (int(binary_text[i]) & 1)
            return flat_image.reshape(image.shape)
        
        def embed_watermark_in_image(image, watermark):
            image_copy = image.copy()
            watermark_resized = cv2.resize(watermark, (image.shape[1], image.shape[0]))
            for i in range(image_copy.shape[0]):
                for j in range(image_copy.shape[1]):
                    if watermark_resized[i, j] == 1:
                        image_copy[i, j] = (image_copy[i, j] // 2) * 2 + 1
                    else:
                        image_copy[i, j] = (image_copy[i, j] // 2) * 2
            return image_copy

        # Encrypt the text and generate the image and watermark
        encrypted_text = encrypt_text(msg, key=b'16bytessymmetric')
        image = generate_random_image(200, 200)
        watermark = generate_watermark(50, 50)
        stego_image = embed_text_in_image(image, encrypted_text)
        stego_image_with_watermark = embed_watermark_in_image(stego_image, watermark)

        # Save the stego image with a dynamic filename
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"stego_image_with_watermark_{timestamp}.png"
        directory = "static/uploaded_stego_images/"
        if not os.path.exists(directory):
            os.makedirs(directory)
        file_path = os.path.join(directory, filename)
        cv2.imwrite(file_path, stego_image_with_watermark)

        # # Convert the watermark NumPy array to bytes
        watermark_bytes = watermark.tobytes()

        # Insert into the database
        query = "INSERT INTO chats (sender_id, receiver_id, cypher_text, watermark, img, sent_time, msg) VALUES (%s, %s, %s, %s, %s, %s, %s)"
        values = (sender_id, receiver_id, encrypted_text, watermark_bytes, file_path, now, msg)
        executionquery(query, values)

    sender_id, sender_name, receiver_id, receiver_name, chat_data_with_image = chat_data_func(sender_id, receiver_id)
    return render_template('chat2.html', 
                           datas=chat_data_with_image, 
                           sender_id=sender_id, 
                           receiver_id=receiver_id,
                           sender_name=sender_name, 
                           receiver_name=receiver_name)





@app.route("/download_image/<chat_id>", methods = ["GET", "POST"])
def download_image(chat_id):
    chat_id = chat_id

    query = "SELECT * FROM chats WHERE id = %s"
    values = (chat_id,)
    chat_data = retrivequery1(query, values)

    query = "UPDATE chats SET download_attempt = download_attempt + 1 WHERE id = %s"
    values = (chat_id, )
    executionquery(query, values)

    os.remove(chat_data[0][5])

    sender_id = session["user_id"]
    receiver_id = chat_data[0][0]

    sender_id, sender_name, receiver_id, receiver_name, chat_data_with_image = chat_data_func(sender_id, receiver_id)
    return render_template('chat2.html', 
                           datas=chat_data_with_image, 
                           sender_id=sender_id, 
                           receiver_id=receiver_id,
                           sender_name=sender_name, 
                           receiver_name=receiver_name)





@app.route("/decrypt/<id>", methods = ["GET", "POST"])
def decrypt(id):
    receiver_id = id
    sender_id = session["user_id"]

    tamper_msg = None
    decrypted_text = None

    if request.method == "POST":
        file = request.files["file"]
        fn = file.filename
        img_path = os.path.join('static/uploaded_stego_images/', fn)
        file.save(img_path)

        def extract_watermark_from_image(image):
            extracted_watermark = np.zeros((image.shape[0], image.shape[1]), dtype=np.uint8)
            for i in range(image.shape[0]):
                for j in range(image.shape[1]):
                    extracted_watermark[i, j] = image[i, j, 0] & 1
            return extracted_watermark

        def calculate_watermark_similarity(stored_watermark, extracted_watermark):
            extracted_watermark_resized = cv2.resize(extracted_watermark, (stored_watermark.shape[1], stored_watermark.shape[0]))
            total_pixels = stored_watermark.size
            matching_pixels = np.sum(stored_watermark == extracted_watermark_resized)
            matching_percentage = (matching_pixels / total_pixels) * 100
            return matching_percentage
        
        def decrypt_text(encrypted_text, key):
            backend = default_backend()
            cipher = Cipher(algorithms.AES(key), modes.CBC(b'16bytesivhereeee'), backend=backend)
            decryptor = cipher.decryptor()
            padded_text = decryptor.update(encrypted_text) + decryptor.finalize()
            unpadder = padding.PKCS7(128).unpadder()
            decrypted_text = unpadder.update(padded_text) + unpadder.finalize()
            return decrypted_text.decode()

    
        image_with_watermark = cv2.imread(img_path)
        extracted_watermark = extract_watermark_from_image(image_with_watermark)

        query = "SELECT * FROM chats WHERE sender_id = %s AND receiver_id = %s"
        values = (receiver_id, sender_id)
        chat_data = retrivequery1(query, values)

        if chat_data:

            matched_watermarks = []
            for data in chat_data:
                retrieved_watermark_bytes = data[4]
                height, width = 50, 50
                retrieved_watermark = np.frombuffer(retrieved_watermark_bytes, dtype=np.uint8).reshape((height, width))
                matching_percentage = calculate_watermark_similarity(retrieved_watermark, extracted_watermark)

                if len(matched_watermarks) == 0:
                    matched_watermarks.append((data[0], matching_percentage))
                else:
                    if matching_percentage > matched_watermarks[0][1]:
                        matched_watermarks = [(data[0], matching_percentage)]
                    elif matching_percentage == matched_watermarks[0][1]:
                        matched_watermarks.append((data[0], matching_percentage))
                    
            if matched_watermarks:
                best_match = max(matched_watermarks, key=lambda x: x[1])

                if best_match[1] == 100:
                    query = "SELECT * FROM chats WHERE id = %s"
                    values = (best_match[0],)
                    matched_watermark_data = retrivequery1(query, values)
                    encrypted_text = matched_watermark_data[0][3]
                    decrypted_text = decrypt_text(encrypted_text, key=b'16bytessymmetric')

                else:
                    tamper_msg = "Possible tampering detected. Mismatch percentage: {:.2f}%".format(100 - best_match[1])
            else:
                tamper_msg = "Possible tampering detected. No matching watermarks found."
        else:
            tamper_msg = "No data available!"

        os.remove(img_path)

    sender_id, sender_name, receiver_id, receiver_name, chat_data_with_image = chat_data_func(sender_id, receiver_id)
    return render_template('chat2.html', 
                           datas=chat_data_with_image, 
                           sender_id=sender_id, 
                           receiver_id=receiver_id,
                           sender_name=sender_name, 
                           receiver_name=receiver_name,
                           decrypted_text=decrypted_text,
                           tamper_msg=tamper_msg)




@app.route('/profile')
def profile():
    email = session['user_email']
    query = "SELECT * FROM users where email = %s"
    values = (email, )
    user_data = retrivequery1(query, values)

    if user_data[0][6]:  
        image_data = base64.b64encode(user_data[0][6]).decode('utf-8')
        user_data[0] = list(user_data[0]) 
        user_data[0][6] = image_data 
    return render_template('profile.html', data = user_data[0])



@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('user_name', None)
    session.pop('user_email', None)
    return render_template('index.html')



if __name__ == '__main__':
    app.run(debug = True)