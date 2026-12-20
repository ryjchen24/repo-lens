def make_blurb(client, model, file_text, chunk_text):
    r = client.messages.create(
        model=model, max_tokens=120,
        messages=[{"role": "user", "content": [
            {"type": "text", "text": f"<document>\n{file_text[:60000]}\n</document>",
             "cache_control": {"type": "ephemeral"}},     # file is cached, so you pay for it once per file
            {"type": "text", "text": f"<chunk>\n{chunk_text}\n</chunk>\n"
             "In 1-2 sentences, say where this chunk sits in the document and what it is for, "
             "to help someone searching for it. Reply with only those sentences."}]}])
    return r.content[0].text.strip()