from hadiths_assistant.pipeline import build_hadiths_assistant, ask

def main():
    
    print("Building the Hadiths assistant...")
    assistant = build_hadiths_assistant()
    print("Assistant ready!\n")

    demo_questions = [
        "What does this collection say about intention?",
        "What is mentioned about kindness?",
        "Which Hadiths in the loaded sources discuss prayer?",
    ]

    for question in demo_questions:
        print("=" * 60)
        print("QUESTION:", question)
        print("-" * 60)
        answer = ask(assistant, question)
        print("ANSWER:", answer)
        print("=" * 60)
        print()


if __name__ == "__main__":
    main()