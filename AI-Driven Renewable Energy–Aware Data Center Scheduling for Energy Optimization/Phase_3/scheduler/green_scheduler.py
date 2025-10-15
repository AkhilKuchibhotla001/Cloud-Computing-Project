import os, time, requests
from kubernetes import client, config, watch

ENERGY_API = os.getenv("ENERGY_API","http://energy-api:5000")
PREDICTOR_API = os.getenv("PREDICTOR_API","http://predictor:5001")
SOLAR_MAX = float(os.getenv("SOLAR_MAX","1000.0"))
W_SOLAR = float(os.getenv("W_SOLAR","0.6"))
W_BATTERY = float(os.getenv("W_BATTERY","0.3"))
W_URGENCY = float(os.getenv("W_URGENCY","0.1"))
W_PRED = float(os.getenv("W_PRED","0.2"))

def get_energy():
    try:
        r = requests.get(f"{ENERGY_API}/nodes", timeout=2)
        return {item['node']: item for item in r.json()}
    except Exception as e:
        print("Energy API error:", e)
        return {}

def call_predictor(history):
    try:
        r = requests.post(f"{PREDICTOR_API}/predict", json={"history_target": history}, timeout=2)
        r.raise_for_status()
        return float(r.json().get("predicted",0.0))
    except:
        return 0.0

def score_node(info, pod):
    solar_norm = info.get("solar",0.0)/SOLAR_MAX
    battery_norm = info.get("battery",0.0)/100.0
    ann = pod.metadata.annotations or {}
    est = float(ann.get("estimated_runtime","60"))
    dl = float(ann.get("deadline","3600"))
    urgency = max(0.0, 1.0 - min(1.0, est/dl))
    # fake history: repeat current solar 24 times
    history = [info.get("solar",0.0)]*24
    pred = call_predictor(history)
    pred_norm = pred/SOLAR_MAX if SOLAR_MAX else 0.0
    score = W_SOLAR*solar_norm + W_BATTERY*battery_norm + W_URGENCY*urgency + W_PRED*pred_norm
    return score

def bind_pod(api, pod, node_name):
    target = client.V1ObjectReference(api_version="v1", kind="Node", name=node_name)
    body = client.V1Binding(target=target, metadata=client.V1ObjectMeta(name=pod.metadata.name))
    api.create_namespaced_binding(namespace=pod.metadata.namespace, body=body)

def run_once():
    try:
        config.load_incluster_config()
    except:
        config.load_kube_config()
    v1 = client.CoreV1Api()
    pods = v1.list_pod_for_all_namespaces().items
    for pod in pods:
        labels = pod.metadata.labels or {}
        if labels.get("green-schedule")!="true":
            continue
        if pod.spec.node_name:
            continue
        energies = get_energy()
        if not energies:
            continue
        best, best_score = None, -1.0
        for node, info in energies.items():
            sc = score_node(info, pod)
            if sc>best_score:
                best_score, best = sc, node
        if best:
            try:
                bind_pod(v1, pod, best)
                print(f"Bound {pod.metadata.name} -> {best} (score={best_score:.3f})")
            except Exception as e:
                print("Bind failed:", e)

if __name__=="__main__":
    # For development run run_once() so it completes. In cluster you can loop/watch.
    run_once()
