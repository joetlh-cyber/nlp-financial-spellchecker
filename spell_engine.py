import re
from collections import Counter, defaultdict


class FinancialSpellChecker:
    """
    Probabilistic Spelling Correction System using Unigram/Bigram Language Models
    and Damerau-Levenshtein Minimum Edit Distance.
    """

    def __init__(self, corpus_path: str):
        self.corpus_path = corpus_path
        self.unigram_counts = Counter()
        self.bigram_counts = defaultdict(Counter)
        self.total_words = 0
        self.vocab = set()
        self.sorted_vocab = []
        self.vocab_by_length = defaultdict(list) 

        self._load_and_build_models()

    def _load_and_build_models(self):
        """Load corpus, normalize tokens, and pre-compute Unigram & Bigram frequencies."""
        with open(self.corpus_path, "r", encoding="utf-8") as f:
            text = f.read().lower()

        # tokenize alphabetic words and filter isolated single-letter artifacts except 'a' and 'i'
        raw_tokens = re.findall(r"\b[a-z]+\b", text)
        tokens = [w for w in raw_tokens if len(w) > 1 or w in {"a", "i"}]

        self.total_words = len(tokens)
        self.unigram_counts = Counter(tokens)
        self.vocab = set(self.unigram_counts.keys())
        self.sorted_vocab = sorted(self.vocab)

        # build length-indexed dictionary for fast candidate pruning
        for word in self.sorted_vocab:
            self.vocab_by_length[len(word)].append(word)

        # build Bigram frequency table
        for i in range(len(tokens) - 1):
            w1, w2 = tokens[i], tokens[i + 1]
            self.bigram_counts[w1][w2] += 1

    def get_unigram_prob(self, word: str) -> float:
        """Laplace (Add-1) smoothed Unigram probability."""
        v_size = len(self.vocab)
        return (self.unigram_counts[word] + 1) / (self.total_words + v_size)

    def get_bigram_prob(self, prev_word: str, curr_word: str) -> float:
        """Laplace (Add-1) smoothed conditional probability P(curr_word | prev_word)."""
        v_size = len(self.vocab)
        prev_count = self.unigram_counts[prev_word]
        bigram_count = self.bigram_counts[prev_word][curr_word]
        return (bigram_count + 1) / (prev_count + v_size)

    @staticmethod
    def damerau_levenshtein_distance(s1: str, s2: str) -> int:
        """
        Compute True Damerau-Levenshtein Distance supporting:
        1. Insertion
        2. Deletion
        3. Substitution
        4. Adjacent Character Transposition (e.g., 'teh' -> 'the')
        """
        len1, len2 = len(s1), len(s2)
        dp = [[0] * (len2 + 1) for _ in range(len1 + 1)]

        for i in range(len1 + 1):
            dp[i][0] = i
        for j in range(len2 + 1):
            dp[0][j] = j

        for i in range(1, len1 + 1):
            for j in range(1, len2 + 1):
                cost = 0 if s1[i - 1] == s2[j - 1] else 1
                dp[i][j] = min(
                    dp[i - 1][j] + 1,       
                    dp[i][j - 1] + 1,       
                    dp[i - 1][j - 1] + cost 
                )
                # transposition of two adjacent characters
                if (
                    i > 1
                    and j > 1
                    and s1[i - 1] == s2[j - 2]
                    and s1[i - 2] == s2[j - 1]
                ):
                    dp[i][j] = min(dp[i][j], dp[i - 2][j - 2] + 1)

        return dp[len1][len2]

    def generate_candidates(
        self, target_word: str, prev_word: str = None, max_dist: int = 2, top_k: int = 5
    ):
        """
        Find candidate corrections using length-based pruning + Damerau-Levenshtein,
        ranked by Edit Distance (asc) and Contextual Probability (desc).
        """
        target = target_word.lower()
        t_len = len(target)
        candidates = []

        for length in range(max(1, t_len - max_dist), t_len + max_dist + 1):
            for vocab_word in self.vocab_by_length.get(length, []):
                if vocab_word == target:
                    continue
                dist = self.damerau_levenshtein_distance(target, vocab_word)
                if dist <= max_dist:
                    
                    if prev_word and prev_word.lower() in self.vocab:
                        context_prob = self.get_bigram_prob(prev_word.lower(), vocab_word)
                    else:
                        context_prob = self.get_unigram_prob(vocab_word)
                    candidates.append((vocab_word, dist, context_prob))

        
        candidates.sort(key=lambda x: (x[1], -x[2]))
        return candidates[:top_k]

    def check_text(self, text: str):
        """
        Analyze input text and detect both:
        - Non-word errors (word not in corpus vocabulary)
        - Real-word errors (word in vocabulary, but contextually improbable via Bigram)
        Returns a list of error dicts with character spans for GUI highlighting.
        """
        errors = []
        matches = list(re.finditer(r"\b[a-zA-Z]+\b", text))

        for idx, match in enumerate(matches):
            raw_word = match.group()
            word_lower = raw_word.lower()
            start_pos, end_pos = match.span()
            prev_word = matches[idx - 1].group().lower() if idx > 0 else None

            # Case1:non-word spelling error
            if word_lower not in self.vocab:
                suggestions = self.generate_candidates(
                    word_lower, prev_word=prev_word, max_dist=2, top_k=5
                )
                errors.append({
                    "word": raw_word,
                    "start": start_pos,
                    "end": end_pos,
                    "type": "Non-word Error",
                    "suggestions": suggestions,
                })

            # Case2:real-word contextual error
            elif prev_word and prev_word in self.vocab and len(word_lower) > 2:
                
                if self.bigram_counts[prev_word][word_lower] == 0:
                    curr_bigram_prob = self.get_bigram_prob(prev_word, word_lower)
                    suggestions = self.generate_candidates(
                        word_lower, prev_word=prev_word, max_dist=1, top_k=5
                    )
                    
                    contextual_alts = [
                        (cand, dist, prob)
                        for cand, dist, prob in suggestions
                        if self.bigram_counts[prev_word][cand] >= 2
                        and prob > curr_bigram_prob * 5
                    ]
                    if contextual_alts:
                        errors.append({
                            "word": raw_word,
                            "start": start_pos,
                            "end": end_pos,
                            "type": "Real-word Error",
                            "suggestions": contextual_alts,
                        })

        return errors