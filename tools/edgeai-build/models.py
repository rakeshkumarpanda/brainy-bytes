"""Write the tiny ONNX models that the in-browser demos of the Edge AI subject run with ONNX Runtime Web.

    content/edge-ai/models/digits-fp32.onnx   a small neural network (64 inputs, 32 hidden, 10 outputs) trained on the
                                              8 by 8 handwritten digits that ship with scikit-learn (1,797 images)
    content/edge-ai/models/digits-int8.onnx   the same model after dynamic INT8 quantisation with onnxruntime
    content/edge-ai/models/digits.json        sizes, test accuracy of both models, and a few test images

The graph is built node by node with onnx.helper, so it is small and easy to read in the ONNX chapter.
Run with the subject's Python environment (see build.py):  /tmp/claude-0/eaenv/bin/python tools/edgeai-build/models.py
"""
import json
import os

import numpy as np
import onnx
import onnxruntime as ort
from onnx import TensorProto, helper, numpy_helper
from onnxruntime.quantization import QuantType, quantize_dynamic
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'content', 'edge-ai', 'models')


def build(clf):
    w1, w2 = (c.astype(np.float32) for c in clf.coefs_)
    b1, b2 = (b.astype(np.float32) for b in clf.intercepts_)
    inits = [numpy_helper.from_array(a, n) for a, n in ((w1, 'W1'), (b1, 'B1'), (w2, 'W2'), (b2, 'B2'))]
    nodes = [
        helper.make_node('MatMul', ['pixels', 'W1'], ['h0'], name='matmul1'),
        helper.make_node('Add', ['h0', 'B1'], ['h1'], name='add1'),
        helper.make_node('Relu', ['h1'], ['h2'], name='relu'),
        helper.make_node('MatMul', ['h2', 'W2'], ['l0'], name='matmul2'),
        helper.make_node('Add', ['l0', 'B2'], ['logits'], name='add2'),
        helper.make_node('Softmax', ['logits'], ['probs'], name='softmax', axis=1),
    ]
    g = helper.make_graph(nodes, 'digits_mlp',
                          [helper.make_tensor_value_info('pixels', TensorProto.FLOAT, ['batch', 64])],
                          [helper.make_tensor_value_info('probs', TensorProto.FLOAT, ['batch', 10])], inits)
    m = helper.make_model(g, opset_imports=[helper.make_opsetid('', 17)], producer_name='brainy-bytes')
    m.ir_version = 8   # readable by older runtimes too
    onnx.checker.check_model(m)
    return m


def acc(path, X, y):
    s = ort.InferenceSession(path, providers=['CPUExecutionProvider'])
    p = s.run(None, {'pixels': X.astype(np.float32)})[0]
    return float((p.argmax(1) == y).mean())


def main():
    os.makedirs(OUT, exist_ok=True)
    d = load_digits()
    Xtr, Xte, ytr, yte = train_test_split(d.data / 16.0, d.target, test_size=0.25, random_state=0, stratify=d.target)
    clf = MLPClassifier(hidden_layer_sizes=(32,), max_iter=600, random_state=0).fit(Xtr, ytr)
    f32 = os.path.join(OUT, 'digits-fp32.onnx')
    i8 = os.path.join(OUT, 'digits-int8.onnx')
    onnx.save(build(clf), f32)
    quantize_dynamic(f32, i8, weight_type=QuantType.QInt8)
    pick = [int(np.where(yte == k)[0][0]) for k in range(10)]
    info = {'fp32_bytes': os.path.getsize(f32), 'int8_bytes': os.path.getsize(i8),
            'fp32_acc': round(acc(f32, Xte, yte), 4), 'int8_acc': round(acc(i8, Xte, yte), 4), 'test_n': int(len(yte)),
            'samples': [{'label': int(yte[i]), 'pixels': [round(float(v), 4) for v in Xte[i]]} for i in pick]}
    json.dump(info, open(os.path.join(OUT, 'digits.json'), 'w'), separators=(',', ':'))
    print({k: v for k, v in info.items() if k != 'samples'})


if __name__ == '__main__':
    main()
