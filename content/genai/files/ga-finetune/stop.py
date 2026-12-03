# 1.1 Fine tuning: when and how
# Example "stop" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Early stopping: keep the checkpoint with the lowest validation loss
val = [1.90, 1.32, 1.05, 0.98, 1.01, 1.07, 1.15]
patience = 2                       # stop after this many epochs without improvement
best, best_epoch, waited = float("inf"), 0, 0
for epoch, loss in enumerate(val, start=1):
    if loss < best:
        best, best_epoch, waited = loss, epoch, 0
        print(f"epoch {epoch}: {loss:.2f}  new best, save checkpoint")
    else:
        waited += 1
        print(f"epoch {epoch}: {loss:.2f}  no better ({waited} of {patience})")
        if waited == patience:
            print("stop. Use the checkpoint from epoch", best_epoch)
            break
