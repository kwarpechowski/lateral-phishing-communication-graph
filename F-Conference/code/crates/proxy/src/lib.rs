pub mod server;

use std::collections::HashMap;

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub enum Stage {
    Index,
    Query,
    Update,
}

#[derive(Debug, Clone)]
pub struct UsageRecord {
    pub stage: Stage,
    pub pipeline: String,
    pub prompt_tokens: u64,
    pub completion_tokens: u64,
    pub model: String,
}

#[derive(Debug, Default)]
pub struct UsageLog {
    pub records: Vec<UsageRecord>,
}

impl UsageLog {
    pub fn add(&mut self, rec: UsageRecord) {
        self.records.push(rec);
    }

    pub fn totals(&self) -> HashMap<(Stage, String), (u64, u64, u64)> {
        let mut out: HashMap<(Stage, String), (u64, u64, u64)> = HashMap::new();
        for r in &self.records {
            let e = out
                .entry((r.stage.clone(), r.pipeline.clone()))
                .or_insert((0, 0, 0));
            e.0 += 1;
            e.1 += r.prompt_tokens;
            e.2 += r.completion_tokens;
        }
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn totals_aggregate_per_stage_and_pipeline() {
        let mut log = UsageLog::default();
        log.add(UsageRecord {
            stage: Stage::Index,
            pipeline: "graphrag".into(),
            prompt_tokens: 100,
            completion_tokens: 50,
            model: "glm-5.2".into(),
        });
        log.add(UsageRecord {
            stage: Stage::Index,
            pipeline: "graphrag".into(),
            prompt_tokens: 30,
            completion_tokens: 20,
            model: "glm-5.2".into(),
        });
        log.add(UsageRecord {
            stage: Stage::Query,
            pipeline: "graphrag".into(),
            prompt_tokens: 10,
            completion_tokens: 5,
            model: "glm-5.2".into(),
        });
        let t = log.totals();
        let idx = t.get(&(Stage::Index, "graphrag".to_string())).unwrap();
        assert_eq!(idx.0, 2);
        assert_eq!(idx.1, 130);
        assert_eq!(idx.2, 70);
        let qry = t.get(&(Stage::Query, "graphrag".to_string())).unwrap();
        assert_eq!(qry.0, 1);
    }
}
