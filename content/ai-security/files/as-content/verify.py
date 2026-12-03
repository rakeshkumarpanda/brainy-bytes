# 2.1 Deepfakes, watermarks and content provenance
# Example "verify" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The process defence that stopped many deepfake payment frauds: verify on a second, known channel
def approve_payment(request):
    checks = [
        request["amount"] <= 100000 or request["second_approver"],
        request["called_back_on_known_number"],
        not request["urgent_and_secret"],
    ]
    return all(checks)

video_call_request = {"amount": 2500000, "second_approver": False,
                      "called_back_on_known_number": False, "urgent_and_secret": True}
print("pay:", approve_payment(video_call_request))
