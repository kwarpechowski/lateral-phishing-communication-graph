use serde::Deserialize;

#[derive(Debug, Clone, Deserialize)]
pub struct Doc {
    #[serde(rename = "_id")]
    pub id: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub text: String,
}

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
pub struct Chunk {
    pub doc_id: String,
    pub title: String,
    pub chunk_idx: usize,
    pub text: String,
}

pub fn load_jsonl(path: &std::path::Path) -> anyhow::Result<Vec<Doc>> {
    let mut docs = Vec::new();
    for line in std::fs::read_to_string(path)?.lines() {
        if line.trim().is_empty() {
            continue;
        }
        docs.push(serde_json::from_str(line)?);
    }
    Ok(docs)
}

pub fn chunk_text(text: &str, size: usize, overlap: usize) -> Vec<String> {
    assert!(overlap < size, "overlap must be smaller than window");
    let chars: Vec<char> = text.chars().collect();
    if chars.is_empty() {
        return vec![String::new()];
    }
    let mut out = Vec::new();
    let mut start = 0usize;
    loop {
        let end = (start + size).min(chars.len());
        out.push(chars[start..end].iter().collect());
        if end == chars.len() {
            break;
        }
        start += size - overlap;
    }
    out
}

pub fn chunk_docs(docs: &[Doc], size: usize, overlap: usize) -> Vec<Chunk> {
    let mut chunks = Vec::new();
    for doc in docs {
        let full = if doc.title.is_empty() {
            doc.text.clone()
        } else {
            format!("{}\n{}", doc.title, doc.text)
        };
        for (idx, text) in chunk_text(&full, size, overlap).into_iter().enumerate() {
            chunks.push(Chunk {
                doc_id: doc.id.clone(),
                title: doc.title.clone(),
                chunk_idx: idx,
                text,
            });
        }
    }
    chunks
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn chunking_windows_and_overlap() {
        let text = "abcdefghij";
        let parts = chunk_text(text, 4, 2);
        assert_eq!(parts, vec!["abcd", "cdef", "efgh", "ghij"]);
    }

    #[test]
    fn short_text_single_chunk() {
        assert_eq!(chunk_text("abc", 4, 2), vec!["abc"]);
    }

    #[test]
    fn loads_docs_and_chunks() {
        let dir = std::env::temp_dir().join(format!("frugal_corpus_{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let path = dir.join("docs.jsonl");
        std::fs::write(
            &path,
            "{\"_id\": \"d1\", \"title\": \"T\", \"text\": \"hello world\"}\n{\"_id\": \"d2\", \"title\": \"\", \"text\": \"x\"}\n",
        )
        .unwrap();
        let docs = load_jsonl(&path).unwrap();
        assert_eq!(docs.len(), 2);
        let chunks = chunk_docs(&docs, 10, 2);
        assert_eq!(chunks.len(), 3);
        assert_eq!(chunks[0].text, "T\nhello wo");
        assert_eq!(chunks[0].chunk_idx, 0);
        assert_eq!(chunks[1].chunk_idx, 1);
        assert_eq!(chunks[1].doc_id, "d1");
        assert_eq!(chunks[2].doc_id, "d2");
        let _ = std::fs::remove_dir_all(&dir);
    }
}
