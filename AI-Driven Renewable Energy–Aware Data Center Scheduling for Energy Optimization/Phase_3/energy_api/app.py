from flask import Flask, jsonify
import random, time, math
app = Flask(__name__)
NODES = ["node-1","node-2","node-3"]

def simulate(node):
    t = (time.time() % 86400)/3600
    solar = int(max(0, 1000 * max(0, math.cos((t-12)/6*math.pi))) + random.gauss(0,40))
    wind = int(max(0, 500 * abs(math.sin((t)/6*math.pi))) + random.gauss(0,20))
    battery = int(max(0, min(100, 60 + random.gauss(0,10))))
    return {"node": node, "solar": solar, "wind": wind, "battery": battery, "timestamp": int(time.time())}

@app.route("/")
def home():
    return jsonify({"message":"Energy API running","endpoints":["/nodes","/node/<name>"]})

@app.route("/nodes")
def nodes():
    return jsonify([simulate(n) for n in NODES])

@app.route("/node/<name>")
def node(name):
    if name not in NODES:
        return jsonify({"error":"unknown"}),404
    return jsonify(simulate(name))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
