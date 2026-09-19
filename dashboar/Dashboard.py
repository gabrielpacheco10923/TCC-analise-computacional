from flask import Flask, render_template, jsonify

app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/dados')
def dados():
    valores = {
        "status": "Aguardando...",
        "contadorA": 0,
        "contadorB": 0,
        "contadorC": 0,
        "contadorD": 0
    }
    return jsonify(valores)

if __name__ == '__main__':
    app.run(debug=True)