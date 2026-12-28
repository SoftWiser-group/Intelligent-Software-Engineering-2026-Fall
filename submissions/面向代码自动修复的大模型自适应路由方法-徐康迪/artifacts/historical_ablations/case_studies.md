# Case Study: Breaking the Homologous Blind Spot via Risk-Aware Escalation Review

This report is auto-generated from locally persisted logs (`raw_c0`, `raw_c1`, `eval`, `dataset`).


---

## Part 1: Breaking the Homologous Blind Spot (Escalation `Fail->Pass` vs. Same-Model `Fail->Fail`)


### A1 (Cross-Model: Qwen→DeepSeek) vs. Phase 1 Same-Model (Qwen→Qwen)
_Found **7** tasks where same-model self-review (`qwen`) remained `Fail->Fail`, while escalation review (`qwen_by_deepseek`) successfully rescued `Fail->Pass`._

#### Task `BigCodeBench/906` (`qwen`: `Fail->Fail` vs. `qwen_by_deepseek`: `Fail->Pass`)

- **Predicted Risk Score (CV-LR)**: `0.556` | **Tokens**: `T0=497`, `T1=1219` (Reasoning: `0`)
- **5 Static Risk Features (C0)**: `CC=6`, `LOC=30`, `AST_Depth=3`, `Ext_APIs=15`, `Ruff_Warn=1` (`F401`)
- **Same-Model Baseline (`qwen`) Behavior**: `code_changed=True` (still failed unit tests)


**Original C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_case_1:
Traceback (most recent call last):
  File "__test__.py", line 79, in test_case_1
AssertionError: 'file2_processed.txt' not found in []
```


**Same-Model (`qwen`) C1 Failure Traceback (tail):**
```text
__test__.TestCases.test_case_1:
Traceback (most recent call last):
  File "__test__.py", line 83, in test_case_1
AssertionError: 'file2_processed.txt' not found in []
```


**Winning Escalation Unified Diff (`C0 -> C1 [qwen_by_deepseek]`):**
```diff
--- BigCodeBench/906 (C0: qwen)
+++ BigCodeBench/906 (C1: qwen_by_deepseek)
@@ -2,34 +2,36 @@
 import os
 import re
 import shutil
+import tempfile
 
 def task_func(source_dir: str, target_dir: str, archive_name: str = 'archive.zip') -> str:
     # Create target directory if it doesn't exist
     os.makedirs(target_dir, exist_ok=True)
     
     # Create a temporary directory to collect files before archiving
-    temp_dir = os.path.join(target_dir, 'temp_archive')
-    os.makedirs(temp_dir, exist_ok=True)
+    temp_dir = tempfile.mkdtemp(dir=target_dir)
     
     try:
-        # Find all processed files (files ending with '_processed')
+        # Find all processed files (files with '_processed' suffix in filename)
         processed_files = []
         for filename in os.listdir(source_dir):
-            if filename.endswith('_processed'):
-                source_path = os.path.join(source_dir, filename)
+            source_path = os.path.join(source_dir, filename)
+            
+            # Skip directories
+            if not os.path.isfile(source_path):
+                continue
+            
+            # Check if filename has '_processed' suffix (before extension)
+            name_without_ext, ext = os.path.splitext(filename)
+            if name_without_ext.endswith('_processed'):
                 target_path = os.path.join(temp_dir, filename)
                 shutil.copy2(source_path, target_path)
                 processed_files.append(filename)
         
-        # If no processed files found, create empty archive
-        if not processed_files:
-            archive_path = os.path.join(target_dir, archive_name)
-            with zipfile.ZipFile(archive_path, 'w') as zipf:
-                pass  # Create empty zip file
-            return archive_path
+        # Create archive path
+        archive_path = os.path.join(target_dir, archive_name)
         
-        # Create archive with collected files
-        archive_path = os.path.join(target_dir, archive_name)
+        # Create archive with collected files (or empty archive if none found)
         with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
             for filename in processed_files:
                 file_path = os.path.join(temp_dir, filename)
```

#### Task `BigCodeBench/1004` (`qwen`: `Fail->Fail` vs. `qwen_by_deepseek`: `Fail->Pass`)

- **Predicted Risk Score (CV-LR)**: `0.524` | **Tokens**: `T0=500`, `T1=1228` (Reasoning: `0`)
- **5 Static Risk Features (C0)**: `CC=2`, `LOC=19`, `AST_Depth=0`, `Ext_APIs=13`, `Ruff_Warn=1` (`B905`)
- **Same-Model Baseline (`qwen`) Behavior**: `code_changed=True` (still failed unit tests)


**Original C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_empty_file:
Traceback (most recent call last):
  File "D:\adaptive-code-review\.venv\Lib\unittest\mock.py", line 1378, in patched
    return func(*newargs, **newkeywargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "__test__.py", line 57, in test_empty_file
  File "__test__.py", line 12, in task_func
  File "D:\adaptive-code-review\.venv\Lib\re\__init__.py", line 216, in findall
    return _compile(pattern, flags).findall(string)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: expected string or bytes-like object, got 'MagicMock'
```


**Same-Model (`qwen`) C1 Failure Traceback (tail):**
```text
t_empty_file:
Traceback (most recent call last):
  File "D:\adaptive-code-review\.venv\Lib\unittest\mock.py", line 1378, in patched
    return func(*newargs, **newkeywargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "__test__.py", line 61, in test_empty_file
  File "__test__.py", line 38, in task_func
  File "__test__.py", line 13, in task_func
  File "D:\adaptive-code-review\.venv\Lib\re\__init__.py", line 216, in findall
    return _compile(pattern, flags).findall(string)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: expected string or bytes-like object, got 'MagicMock'
```


**Winning Escalation Unified Diff (`C0 -> C1 [qwen_by_deepseek]`):**
```diff
--- BigCodeBench/1004 (C0: qwen)
+++ BigCodeBench/1004 (C1: qwen_by_deepseek)
@@ -5,8 +5,8 @@
 
 def task_func(url):
     # Download the text file from the URL
-    response = urllib.request.urlopen(url)
-    text = response.read().decode('utf-8')
+    with urllib.request.urlopen(url) as response:
+        text = response.read().decode('utf-8')
     
     # Extract words using regex (sequences of alphanumeric characters)
     words = re.findall(r'[a-zA-Z0-9]+', text)
@@ -18,7 +18,10 @@
     most_common = word_counts.most_common(10)
     
     # Extract words and their counts for plotting
-    words_list, counts_list = zip(*most_common) if most_common else ([], [])
+    if most_common:
+        words_list, counts_list = zip(*most_common)
+    else:
+        words_list, counts_list = [], []
     
     # Create bar chart
     fig, ax = plt.subplots(figsize=(10, 6))
```

#### Task `BigCodeBench/108` (`qwen`: `Fail->Fail` vs. `qwen_by_deepseek`: `Fail->Pass`)

- **Predicted Risk Score (CV-LR)**: `0.522` | **Tokens**: `T0=837`, `T1=1684` (Reasoning: `0`)
- **5 Static Risk Features (C0)**: `CC=12`, `LOC=44`, `AST_Depth=2`, `Ext_APIs=16`, `Ruff_Warn=2` (`B904,B904`)
- **Same-Model Baseline (`qwen`) Behavior**: `code_changed=True` (still failed unit tests)


**Original C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_additive_model:
Traceback (most recent call last):
  File "__test__.py", line 132, in test_additive_model
AssertionError: '-1.1472304587793283e-15,3.700743415417195[632 chars]e-17' != '0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0[74 chars],0.0'
Diff is 803 characters long. Set self.maxDiff to None to see it. : DataFrame contents should match the expected output
```


**Same-Model (`qwen`) C1 Failure Traceback (tail):**
```text
__test__.TestCases.test_additive_model:
Traceback (most recent call last):
  File "__test__.py", line 133, in test_additive_model
AssertionError: '-1.1472304587793283e-15,3.700743415417195[632 chars]e-17' != '0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0.0,0[74 chars],0.0'
Diff is 803 characters long. Set self.maxDiff to None to see it. : DataFrame contents should match the expected output
```


**Winning Escalation Unified Diff (`C0 -> C1 [qwen_by_deepseek]`):**
```diff
--- BigCodeBench/108 (C0: qwen)
+++ BigCodeBench/108 (C1: qwen_by_deepseek)
@@ -42,12 +42,27 @@
             df = df.copy()
             df.index = pd.date_range(start='2020-01-01', periods=len(df), freq=freq)
     
+    # Determine period for seasonal decomposition
+    if freq == 'M':
+        period = 12
+    elif freq == 'W':
+        period = 52
+    elif freq == 'D':
+        period = 7
+    elif freq == 'Q':
+        period = 4
+    elif freq == 'Y' or freq == 'A':
+        period = 1
+    else:
+        # For other frequencies, try to infer a reasonable period
+        period = 1
+    
     # Perform seasonal decomposition
     try:
         decomposition_result = seasonal_decompose(
             df['value'], 
             model=decomposition_model, 
-            period=12 if freq == 'M' else (7 if freq == 'W' else 1)
+            period=period
         )
     except Exception as e:
         raise ValueError(f"Error during decomposition: {str(e)}")
```


### A2 (System 1→2: DeepSeek→ThinkLow) vs. Phase 1 Same-Model (DeepSeek→DeepSeek)
_Found **3** tasks where same-model self-review (`deepseek`) remained `Fail->Fail`, while escalation review (`deepseek_thinklow`) successfully rescued `Fail->Pass`._

#### Task `BigCodeBench/458` (`deepseek`: `Fail->Fail` vs. `deepseek_thinklow`: `Fail->Pass`)

- **Predicted Risk Score (CV-LR)**: `0.645` | **Tokens**: `T0=631`, `T1=9418` (Reasoning: `8359`)
- **5 Static Risk Features (C0)**: `CC=8`, `LOC=32`, `AST_Depth=3`, `Ext_APIs=8`, `Ruff_Warn=0` (`nan`)
- **Same-Model Baseline (`deepseek`) Behavior**: `code_changed=True` (still failed unit tests)


**Original C0 Failure Traceback (tail):**
```text
in assert_numpy_array_equal
    _raise(left, right, err_msg)
  File "D:\adaptive-code-review\.venv\Lib\site-packages\pandas\_testing\asserters.py", line 690, in _raise
    raise_assert_detail(obj, msg, left, right, index_values=index_values)
  File "D:\adaptive-code-review\.venv\Lib\site-packages\pandas\_testing\asserters.py", line 620, in raise_assert_detail
    raise AssertionError(msg)
AssertionError: DataFrame.iloc[:, 2] (column name="c") are different

DataFrame.iloc[:, 2] (column name="c") values are different (100.0 %)
[index]: [0, 1, 2]
[left]:  [10.0, 10.0, 10.0]
[right]: [10, 10, 10]
```


**Same-Model (`deepseek`) C1 Failure Traceback (tail):**
```text
in assert_numpy_array_equal
    _raise(left, right, err_msg)
  File "D:\adaptive-code-review\.venv\Lib\site-packages\pandas\_testing\asserters.py", line 690, in _raise
    raise_assert_detail(obj, msg, left, right, index_values=index_values)
  File "D:\adaptive-code-review\.venv\Lib\site-packages\pandas\_testing\asserters.py", line 620, in raise_assert_detail
    raise AssertionError(msg)
AssertionError: DataFrame.iloc[:, 2] (column name="c") are different

DataFrame.iloc[:, 2] (column name="c") values are different (100.0 %)
[index]: [0, 1, 2]
[left]:  [10.0, 10.0, 10.0]
[right]: [10, 10, 10]
```


**Escalation Reasoning Excerpt (`deepseek_thinklow`):**
```text
We need answer with final code only? We need review and fix. Need inspect candidate. Task: "Load a JSON string into a dictionary, normalize the dictionary by doubling the numerical values, and then create a Pandas DataFrame from the dictionary. ... handles simple flat dictionaries, with values that are either single numerical values, lists of numerical values, or strings that can be interpreted as numbers. It doubles the values of numerical data types within the dictionary, including those within lists and those in strings (which are extracted using regex), but the function does not process nested dictionaries. Finally, it returns the DataFrame with numerical values stored as floats and othe...
```


**Winning Escalation Unified Diff (`C0 -> C1 [deepseek_thinklow]`):**
```diff
--- BigCodeBench/458 (C0: deepseek)
+++ BigCodeBench/458 (C1: deepseek_thinklow)
@@ -2,21 +2,9 @@
 import re
 import pandas as pd
 
+_NUMERIC_STRING_RE = re.compile(r"^\s*[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?\s*$")
+
 def task_func(json_str):
-    """
-    Load a JSON string into a dictionary, normalize the dictionary by doubling
-    numerical values, and then create a Pandas DataFrame from the dictionary.
-
-    Parameters
-    ----------
-    json_str : str
-        JSON string representing a flat dictionary.
-
-    Returns
-    -------
-    pd.DataFrame
-        DataFrame created from the normalized dictionary.
-    """
     if not json_str or not json_str.strip():
         return pd.DataFrame()
 
@@ -29,26 +17,25 @@
         return pd.DataFrame()
 
     def double_value(value):
+        if isinstance(value, bool):
+            return value
         if isinstance(value, (int, float)):
             return float(value * 2)
-        elif isinstance(value, list):
+        if isinstance(value, list):
             return [double_value(v) for v in value]
-        elif isinstance(value, str):
-            # Extract all numbers from the string using regex
-            numbers = re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", value)
-            if numbers:
-                # Double each number found and replace in the original string
-                for num in numbers:
-                    doubled = str(float(num) * 2)
-                    value = value.replace(num, doubled, 1)
+        if isinstance(value, str):
+            if _NUMERIC_STRING_RE.match(value):
+                return float(value.strip()) * 2
             return value
-        else:
-            return value
+        return value
 
     normalized_data = {key: double_value(value) for key, value in data.items()}
 
     try:
-        df = pd.DataFrame(normalized_data)
+        if any(isinstance(v, list) for v in normalized_data.values()):
+            df = pd.DataFrame(normalized_data)
+        else:
+            df = pd.DataFrame(normalized_data, index=[0])
     except Exception:
         return pd.DataFrame()
 
```

#### Task `BigCodeBench/526` (`deepseek`: `Fail->Fail` vs. `deepseek_thinklow`: `Fail->Pass`)

- **Predicted Risk Score (CV-LR)**: `0.477` | **Tokens**: `T0=401`, `T1=3252` (Reasoning: `2446`)
- **5 Static Risk Features (C0)**: `CC=8`, `LOC=23`, `AST_Depth=3`, `Ext_APIs=7`, `Ruff_Warn=0` (`nan`)
- **Same-Model Baseline (`deepseek`) Behavior**: `code_changed=False` (still failed unit tests)


**Original C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_case_3:
Traceback (most recent call last):
  File "__test__.py", line 69, in test_case_3
AssertionError: Lists differ: ['a'] != ['a', 'b']

Second list contains 1 additional elements.
First extra element 1:
'b'

- ['a']
+ ['a', 'b']
```


**Same-Model (`deepseek`) C1 Failure Traceback (tail):**
```text
__test__.TestCases.test_case_3:
Traceback (most recent call last):
  File "__test__.py", line 69, in test_case_3
AssertionError: Lists differ: ['a'] != ['a', 'b']

Second list contains 1 additional elements.
First extra element 1:
'b'

- ['a']
+ ['a', 'b']
```


**Escalation Reasoning Excerpt (`deepseek_thinklow`):**
```text
We need answer final code block. Need review. Candidate seems mostly correct. Need inspect spec: Read list of dictionaries from JSON file, calculate mean and median for each key (ignoring non-numeric or missing values), convert results into DataFrame. Output df indexed and sorted by variable names (keys), columns 'mean' and 'median'. Candidate: loads JSON. Assumes data list. Iterates records, if dict, keys values int/float not bool. Missing values naturally ignored. Compute np.mean/median, float. DataFrame from_dict orient index, sort_index. Issues? If input JSON top-level not list? Spec says list. Maybe should handle. Also bool is subclass of int; ignoring bool likely good. Could values be ...
```


**Winning Escalation Unified Diff (`C0 -> C1 [deepseek_thinklow]`):**
```diff
--- BigCodeBench/526 (C0: deepseek)
+++ BigCodeBench/526 (C1: deepseek_thinklow)
@@ -2,31 +2,39 @@
 import pandas as pd
 import numpy as np
 from collections import defaultdict
+
 
 def task_func(input_file="data.json"):
     # Load JSON data
     with open(input_file, 'r') as f:
         data = json.load(f)
 
-    # Collect numeric values for each key
-    values_dict = defaultdict(list)
+    # Collect all keys and numeric values for each key
+    numeric_values = defaultdict(list)
+    all_keys = set()
+
     for record in data:
         if isinstance(record, dict):
+            all_keys.update(record.keys())
             for key, value in record.items():
-                if isinstance(value, (int, float)) and not isinstance(value, bool):
-                    values_dict[key].append(value)
+                if (
+                    isinstance(value, (int, float))
+                    and not isinstance(value, bool)
+                    and np.isfinite(value)
+                ):
+                    numeric_values[key].append(value)
 
-    # Compute mean and median for each key
+    # Compute mean and median for every key, using NaN when no valid values exist
     results = {}
-    for key, values in values_dict.items():
-        if values:  # Only include keys with at least one numeric value
-            results[key] = {
-                'mean': float(np.mean(values)),
-                'median': float(np.median(values))
-            }
+    for key in all_keys:
+        values = numeric_values.get(key, [])
+        results[key] = {
+            'mean': float(np.mean(values)) if values else np.nan,
+            'median': float(np.median(values)) if values else np.nan
+        }
 
-    # Convert to DataFrame and sort by index
-    df = pd.DataFrame.from_dict(results, orient='index')
+    # Convert to DataFrame with required columns and sorted index
+    df = pd.DataFrame.from_dict(results, orient='index', columns=['mean', 'median'])
     df = df.sort_index()
 
     return df
```

#### Task `BigCodeBench/302` (`deepseek`: `Fail->Fail` vs. `deepseek_thinklow`: `Fail->Pass`)

- **Predicted Risk Score (CV-LR)**: `0.231` | **Tokens**: `T0=845`, `T1=5067` (Reasoning: `3523`)
- **5 Static Risk Features (C0)**: `CC=12`, `LOC=26`, `AST_Depth=3`, `Ext_APIs=5`, `Ruff_Warn=0` (`nan`)
- **Same-Model Baseline (`deepseek`) Behavior**: `code_changed=True` (still failed unit tests)


**Original C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_basic_functionality:
Traceback (most recent call last):
  File "__test__.py", line 79, in test_basic_functionality
AttributeError: 'tuple' object has no attribute 'equals'
```


**Same-Model (`deepseek`) C1 Failure Traceback (tail):**
```text
__test__.TestCases.test_basic_functionality:
Traceback (most recent call last):
  File "__test__.py", line 77, in test_basic_functionality
AttributeError: 'tuple' object has no attribute 'equals'
```


**Escalation Reasoning Excerpt (`deepseek_thinklow`):**
```text
We need review candidate implementation. Need output revised code if bugs. Let's inspect spec. Task: "Processes a pandas DataFrame by splitting lists in the 'Value' column into separate columns, calculates the Pearson correlation coefficient between these columns, and optionally visualizes the correlation matrix using a heatmap. Note that: This function use "Correlation Heatmap" as the title of the heatmap plot. The function should raise the exception for: If the DataFrame input is empty or have invalid 'Value', this function will raise ValueError. The function should output with: DataFrame: A pandas DataFrame containing the correlation coefficients among the lists in the 'Value' column. Axe...
```


**Winning Escalation Unified Diff (`C0 -> C1 [deepseek_thinklow]`):**
```diff
--- BigCodeBench/302 (C0: deepseek)
+++ BigCodeBench/302 (C1: deepseek_thinklow)
@@ -23,45 +23,41 @@
     -------
     pandas.DataFrame
         Correlation matrix of the split 'Value' columns.
-    matplotlib.axes.Axes or None
-        Axes object of the heatmap if plot is True, otherwise None.
+    tuple
+        If plot is True, returns a tuple (correlation_matrix, matplotlib.axes.Axes).
 
     Raises
     ------
     ValueError
         If the input DataFrame is empty, missing required columns, or contains invalid 'Value' entries.
     """
-    # Validate input DataFrame
     if df is None or df.empty:
         raise ValueError("Input DataFrame is empty.")
-    
+
     if not all(col in df.columns for col in COLUMNS):
         raise ValueError(f"Input DataFrame must contain columns {COLUMNS}.")
-    
-    # Validate 'Value' column: each entry must be a list/tuple of numeric values
+
+    # Validate 'Value' column: each entry must be a non-empty list/tuple of numeric values
     for idx, val in df['Value'].items():
         if not isinstance(val, (list, tuple)):
             raise ValueError(f"Invalid 'Value' at index {idx}: expected list or tuple, got {type(val).__name__}.")
         if len(val) == 0:
             raise ValueError(f"Invalid 'Value' at index {idx}: list is empty.")
         for item in val:
-            if not isinstance(item, (int, float)) or isinstance(item, bool):
+            if isinstance(item, bool) or not isinstance(item, (int, float)):
                 raise ValueError(f"Invalid 'Value' at index {idx}: non-numeric item {item!r} found.")
-    
+
     # Split lists into separate columns
     split_df = pd.DataFrame(df['Value'].tolist(), index=df.index)
-    
-    # Ensure all lists have the same length (already guaranteed by DataFrame construction)
+
     # Calculate Pearson correlation matrix
     corr_matrix = split_df.corr(method='pearson')
-    
-    # Optional heatmap
-    ax = None
+
     if plot:
-        fig, ax = plt.subplots(figsize=(8, 6))
-        sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', fmt='.2f', 
+        _, ax = plt.subplots(figsize=(8, 6))
+        sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', fmt='.2f',
                     linewidths=0.5, ax=ax)
         ax.set_title('Correlation Heatmap')
-        # Return the Axes object; caller can use plt.show() if needed
-    
-    return corr_matrix, ax
+        return corr_matrix, ax
+
+    return corr_matrix
```


---

## Part 2: Per-Experiment Representative Transitions (`Fail->Pass` & `Pass->Fail`)


### Experiment: Baseline: Qwen3-Coder-Flash Self-Review (`qwen`, n=148)


#### Positive Cases (`Fail -> Pass`, Top Risk Rescued)

##### Task `BigCodeBench/532` (`Fail->Pass`)

- **Predicted Risk Score**: `0.461` | **Tokens**: `T0=605`, `T1=1324`
- **5 Static Risk Features (C0)**: `CC=1`, `LOC=21`, `AST_Depth=0`, `Ext_APIs=11`, `Ruff_Warn=0` (`nan`)


**C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_case_1:
Traceback (most recent call last):
  File "__test__.py", line 60, in test_case_1
AssertionError: Counter({1: 1, 2: 1, 3: 1, 4: 1, 5: 1}) != Counter()
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/532 (C0: qwen)
+++ BigCodeBench/532 (C1: qwen)
@@ -7,8 +7,11 @@
     # Get the 'value' column
     values = df['value']
     
-    # Count duplicate values
-    counter = Counter(values)
+    # Count all values
+    all_counts = Counter(values)
+    
+    # Filter to only include values that appear more than once (duplicates)
+    counter = Counter({k: v for k, v in all_counts.items() if v > 1})
     
     # Create the histogram
     fig, ax = plt.subplots(figsize=(10, 6))
```


#### Negative Cases (`Pass -> Fail`, Over-Review Regression)

##### Task `BigCodeBench/367` (`Pass->Fail`)

- **Predicted Risk Score**: `0.487` | **Tokens**: `T0=502`, `T1=1166`
- **5 Static Risk Features (C0)**: `CC=6`, `LOC=23`, `AST_Depth=2`, `Ext_APIs=8`, `Ruff_Warn=1` (`F841`)


**C1 Regression Traceback (tail):**
```text
__test__.TestCases.test_case_4:
Traceback (most recent call last):
  File "__test__.py", line 102, in test_case_4
  File "D:\adaptive-code-review\.venv\Lib\site-packages\matplotlib\axes\_base.py", line 1547, in __getitem__
    return [artist
           ^^^^^^^
IndexError: list index out of range
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/367 (C0: qwen)
+++ BigCodeBench/367 (C1: qwen)
@@ -7,6 +7,17 @@
     for activity in activities:
         if not isinstance(activity, datetime):
             raise TypeError("If the activities are not datetime objects.")
+    
+    # Handle empty list case
+    if not activities:
+        # Create empty chart with proper labels
+        fig, ax = plt.subplots(figsize=(10, 6))
+        ax.set_xlabel('Day of the Week')
+        ax.set_ylabel('Number of Activities')
+        ax.set_title('Weekly Activity')
+        plt.xticks(rotation=45)
+        plt.tight_layout()
+        return ax
     
     # Count activities by day of the week
     day_counts = defaultdict(int)
```

##### Task `BigCodeBench/1053` (`Pass->Fail`)

- **Predicted Risk Score**: `0.558` | **Tokens**: `T0=1060`, `T1=2216`
- **5 Static Risk Features (C0)**: `CC=9`, `LOC=44`, `AST_Depth=2`, `Ext_APIs=16`, `Ruff_Warn=4` (`B905,B007,B905,B904`)


**C1 Regression Traceback (tail):**
```text
__test__.TestCases.test_empty_file:
Traceback (most recent call last):
  File "D:\adaptive-code-review\.venv\Lib\unittest\mock.py", line 1378, in patched
    return func(*newargs, **newkeywargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "__test__.py", line 153, in test_empty_file
AssertionError: <Axes: title={'center': 'Top 10 Most Common Words'}, xlabel='Words', ylabel='Frequency'> is not None
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/1053 (C0: qwen)
+++ BigCodeBench/1053 (C1: qwen)
@@ -16,21 +16,36 @@
             # Look for column with 'Text' in its name or use first column
             text_column = 'Text' if 'Text' in df.columns else df.columns[0]
         
-        # Get text data
+        # Get text data and filter out NaN values
         text_data = df[text_column].dropna().astype(str).tolist()
         
-        # Join all text into one string for vectorization
-        combined_text = ' '.join(text_data)
+        # Handle empty text data
+        if not text_data:
+            # Create empty plot with appropriate labels
+            fig, ax = plt.subplots(figsize=(10, 6))
+            ax.set_xlabel('Words')
+            ax.set_ylabel('Frequency')
+            ax.set_title('Top 10 Most Common Words')
+            plt.tight_layout()
+            
+            if save_path:
+                plt.savefig(save_path)
+                plt.close()
+                return None
+            else:
+                return ax
         
         # Create CountVectorizer with custom stop words
+        # Note: We need to pass stop_words as a list, not None
         vectorizer = CountVectorizer(stop_words=STOP_WORDS, lowercase=True)
         
-        # Fit and transform the text data
-        word_matrix = vectorizer.fit_transform([combined_text])
+        # Fit and transform the text data (each row is treated as a separate document)
+        word_matrix = vectorizer.fit_transform(text_data)
         
         # Get feature names (words) and their counts
         feature_names = vectorizer.get_feature_names_out()
-        counts = word_matrix.toarray()[0]
+        # Sum counts across all documents
+        counts = word_matrix.sum(axis=0).A1  # .A1 converts matrix to 1D array
         
         # Create a dictionary of word counts
         word_counts = dict(zip(feature_names, counts))
@@ -38,6 +53,22 @@
         # Sort by count in descending order and get top 10
         sorted_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
         top_10_words = sorted_words[:10]
+        
+        # Handle case where there are fewer than 10 words
+        if not top_10_words:
+            # Create empty plot
+            fig, ax = plt.subplots(figsize=(10, 6))
+            ax.set_xlabel('Words')
+            ax.set_ylabel('Frequency')
+            ax.set_title('Top 10 Most Common Words')
+            plt.tight_layout()
+            
+            if save_path:
+                plt.savefig(save_path)
+                plt.close()
+                return None
+            else:
+                return ax
         
         # Extract words and counts for plotting
         words = [word for word, count in top_10_words]
```


### Experiment: Baseline: DeepSeek-V4-Pro Self-Review (No-Think) (`deepseek`, n=148)


#### Positive Cases (`Fail -> Pass`, Top Risk Rescued)

##### Task `BigCodeBench/13` (`Fail->Pass`)

- **Predicted Risk Score**: `0.556` | **Tokens**: `T0=1076`, `T1=2257`
- **5 Static Risk Features (C0)**: `CC=12`, `LOC=50`, `AST_Depth=3`, `Ext_APIs=7`, `Ruff_Warn=4` (`F401,B904,B904,B904`)


**C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_case_1:
Traceback (most recent call last):
  File "D:\adaptive-code-review\.venv\Lib\unittest\mock.py", line 1378, in patched
    return func(*newargs, **newkeywargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "__test__.py", line 106, in test_case_1
AssertionError: 0 != 2
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/13 (C0: deepseek)
+++ BigCodeBench/13 (C1: deepseek)
@@ -1,6 +1,7 @@
 import subprocess
 import ftplib
 import os
+import urllib.parse
 
 def task_func(ftp_server='ftp.dlptest.com', ftp_user='dlpuser', ftp_password='rNrKYTX9g7z3RgJRmxWuGHbeu', ftp_dir='/ftp/test'):
     """
@@ -40,31 +41,40 @@
         except Exception as e:
             raise Exception(f"Failed to change to directory {ftp_dir} on server {ftp_server}: {str(e)}")
 
-        # List files in the directory
-        file_list = []
-        ftp.retrlines('LIST', file_list.append)
+        # List files in the directory using nlst (returns filenames only)
+        try:
+            filenames = ftp.nlst()
+        except Exception:
+            # Fallback to LIST parsing if nlst is not supported
+            file_list = []
+            ftp.retrlines('LIST', file_list.append)
+            filenames = []
+            for line in file_list:
+                parts = line.split()
+                if len(parts) >= 9:
+                    filename = ' '.join(parts[8:])
+                    if not parts[0].startswith('d'):
+                        filenames.append(filename)
 
-        # Parse the file listing to extract filenames
-        filenames = []
-        for line in file_list:
-            parts = line.split()
-            if len(parts) >= 9:
-                # Standard Unix-style listing: permissions, links, owner, group, size, month, day, time, name
-                filename = ' '.join(parts[8:])
-                # Skip directories (those starting with 'd' in permissions)
-                if not parts[0].startswith('d'):
-                    filenames.append(filename)
+        # Ensure ftp_dir ends with a slash for URL construction
+        if not ftp_dir.endswith('/'):
+            ftp_dir_with_slash = ftp_dir + '/'
+        else:
+            ftp_dir_with_slash = ftp_dir
 
         # Download each file using wget
         for filename in filenames:
             attempted_files.append(filename)
-            ftp_url = f"ftp://{ftp_user}:{ftp_password}@{ftp_server}{ftp_dir}/{filename}"
+            # URL-encode the filename to handle special characters
+            encoded_filename = urllib.parse.quote(filename)
+            ftp_url = f"ftp://{ftp_user}:{ftp_password}@{ftp_server}{ftp_dir_with_slash}{encoded_filename}"
             try:
                 subprocess.run(
                     ['wget', '-q', ftp_url],
                     check=False,
                     stdout=subprocess.DEVNULL,
-                    stderr=subprocess.DEVNULL
+                    stderr=subprocess.DEVNULL,
+                    timeout=60
                 )
             except Exception:
                 # Ignore individual download failures, but still record the attempt
```

##### Task `BigCodeBench/445` (`Fail->Pass`)

- **Predicted Risk Score**: `0.424` | **Tokens**: `T0=504`, `T1=1188`
- **5 Static Risk Features (C0)**: `CC=5`, `LOC=19`, `AST_Depth=1`, `Ext_APIs=7`, `Ruff_Warn=0` (`nan`)


**C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_case_3:
Traceback (most recent call last):
  File "__test__.py", line 55, in test_case_3
  File "__test__.py", line 18, in task_func
ValueError: At least 4 points are required for a 2D Voronoi diagram
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/445 (C0: deepseek)
+++ BigCodeBench/445 (C1: deepseek)
@@ -14,12 +14,19 @@
     if points.ndim != 2 or points.shape[1] != 2:
         raise ValueError("points must be of shape (n, 2)")
     
-    if len(points) < 4:
-        raise ValueError("At least 4 points are required for a 2D Voronoi diagram")
+    if len(points) < 2:
+        raise ValueError("At least 2 points are required for a 2D Voronoi diagram")
     
-    # Apply jittering
+    # Validate finite values
+    if not np.all(np.isfinite(points)):
+        raise ValueError("points must contain only finite values")
+    
+    # Apply jittering to avoid degenerate configurations
     rng = np.random.default_rng(seed)
-    jitter = rng.normal(scale=1e-9, size=points.shape)
+    # Use a scale relative to the data spread, with a minimum floor
+    data_range = np.ptp(points, axis=0)
+    scale = np.maximum(data_range * 1e-6, 1e-12)
+    jitter = rng.normal(scale=scale, size=points.shape)
     jittered_points = points + jitter
     
     # Compute Voronoi diagram
```


#### Negative Cases (`Pass -> Fail`, Over-Review Regression)

##### Task `BigCodeBench/971` (`Pass->Fail`)

- **Predicted Risk Score**: `0.430` | **Tokens**: `T0=533`, `T1=1087`
- **5 Static Risk Features (C0)**: `CC=5`, `LOC=17`, `AST_Depth=2`, `Ext_APIs=8`, `Ruff_Warn=1` (`F401`)


**C1 Regression Traceback (tail):**
```text
__test__.TestCases.test_case_10:
Traceback (most recent call last):
  File "__test__.py", line 129, in test_case_10
AssertionError: False is not true
```


**Unified Code Diff (`C0 -> C1`):**
```diff
(no textual diff)
```

##### Task `BigCodeBench/1053` (`Pass->Fail`)

- **Predicted Risk Score**: `0.630` | **Tokens**: `T0=1010`, `T1=2541`
- **5 Static Risk Features (C0)**: `CC=5`, `LOC=34`, `AST_Depth=2`, `Ext_APIs=16`, `Ruff_Warn=1` (`B904`)


**C1 Regression Traceback (tail):**
```text
__test__.TestCases.test_empty_file:
Traceback (most recent call last):
  File "D:\adaptive-code-review\.venv\Lib\unittest\mock.py", line 1378, in patched
    return func(*newargs, **newkeywargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "__test__.py", line 132, in test_empty_file
AssertionError: <Axes: title={'center': 'Top 10 Most Common Words'}, xlabel='Words', ylabel='Frequency'> is not None
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/1053 (C0: deepseek)
+++ BigCodeBench/1053 (C1: deepseek)
@@ -26,6 +26,23 @@
         else:
             text_data = df.iloc[:, 0].astype(str).tolist()
         
+        # Handle empty text data
+        if not text_data or all(not text.strip() for text in text_data):
+            # Create an empty plot
+            fig, ax = plt.subplots(figsize=(10, 6))
+            ax.bar([], [], color='skyblue')
+            ax.set_xlabel('Words')
+            ax.set_ylabel('Frequency')
+            ax.set_title('Top 10 Most Common Words')
+            ax.tick_params(axis='x', rotation=45)
+            
+            if save_path is not None:
+                plt.savefig(save_path, bbox_inches='tight')
+                plt.close(fig)
+                return None
+            else:
+                return ax
+        
         # Create a CountVectorizer with stop words
         vectorizer = CountVectorizer(stop_words=STOP_WORDS)
         
@@ -53,7 +70,7 @@
         ax.tick_params(axis='x', rotation=45)
         
         # Save or display the plot
-        if save_path:
+        if save_path is not None:
             plt.savefig(save_path, bbox_inches='tight')
             plt.close(fig)
             return None
```


### Experiment: A1 Escalation: Qwen3-Flash → DeepSeek-V4-Pro (`qwen_by_deepseek`, n=148)


#### Positive Cases (`Fail -> Pass`, Top Risk Rescued)

##### Task `BigCodeBench/906` (`Fail->Pass`)

- **Predicted Risk Score**: `0.556` | **Tokens**: `T0=497`, `T1=1219`
- **5 Static Risk Features (C0)**: `CC=6`, `LOC=30`, `AST_Depth=3`, `Ext_APIs=15`, `Ruff_Warn=1` (`F401`)


**C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_case_1:
Traceback (most recent call last):
  File "__test__.py", line 79, in test_case_1
AssertionError: 'file2_processed.txt' not found in []
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/906 (C0: qwen)
+++ BigCodeBench/906 (C1: qwen_by_deepseek)
@@ -2,34 +2,36 @@
 import os
 import re
 import shutil
+import tempfile
 
 def task_func(source_dir: str, target_dir: str, archive_name: str = 'archive.zip') -> str:
     # Create target directory if it doesn't exist
     os.makedirs(target_dir, exist_ok=True)
     
     # Create a temporary directory to collect files before archiving
-    temp_dir = os.path.join(target_dir, 'temp_archive')
-    os.makedirs(temp_dir, exist_ok=True)
+    temp_dir = tempfile.mkdtemp(dir=target_dir)
     
     try:
-        # Find all processed files (files ending with '_processed')
+        # Find all processed files (files with '_processed' suffix in filename)
         processed_files = []
         for filename in os.listdir(source_dir):
-            if filename.endswith('_processed'):
-                source_path = os.path.join(source_dir, filename)
+            source_path = os.path.join(source_dir, filename)
+            
+            # Skip directories
+            if not os.path.isfile(source_path):
+                continue
+            
+            # Check if filename has '_processed' suffix (before extension)
+            name_without_ext, ext = os.path.splitext(filename)
+            if name_without_ext.endswith('_processed'):
                 target_path = os.path.join(temp_dir, filename)
                 shutil.copy2(source_path, target_path)
                 processed_files.append(filename)
         
-        # If no processed files found, create empty archive
-        if not processed_files:
-            archive_path = os.path.join(target_dir, archive_name)
-            with zipfile.ZipFile(archive_path, 'w') as zipf:
-                pass  # Create empty zip file
-            return archive_path
+        # Create archive path
+        archive_path = os.path.join(target_dir, archive_name)
         
-        # Create archive with collected files
-        archive_path = os.path.join(target_dir, archive_name)
+        # Create archive with collected files (or empty archive if none found)
         with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
             for filename in processed_files:
                 file_path = os.path.join(temp_dir, filename)
```

##### Task `BigCodeBench/1004` (`Fail->Pass`)

- **Predicted Risk Score**: `0.524` | **Tokens**: `T0=500`, `T1=1228`
- **5 Static Risk Features (C0)**: `CC=2`, `LOC=19`, `AST_Depth=0`, `Ext_APIs=13`, `Ruff_Warn=1` (`B905`)


**C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_empty_file:
Traceback (most recent call last):
  File "D:\adaptive-code-review\.venv\Lib\unittest\mock.py", line 1378, in patched
    return func(*newargs, **newkeywargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "__test__.py", line 57, in test_empty_file
  File "__test__.py", line 12, in task_func
  File "D:\adaptive-code-review\.venv\Lib\re\__init__.py", line 216, in findall
    return _compile(pattern, flags).findall(string)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
TypeError: expected string or bytes-like object, got 'MagicMock'
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/1004 (C0: qwen)
+++ BigCodeBench/1004 (C1: qwen_by_deepseek)
@@ -5,8 +5,8 @@
 
 def task_func(url):
     # Download the text file from the URL
-    response = urllib.request.urlopen(url)
-    text = response.read().decode('utf-8')
+    with urllib.request.urlopen(url) as response:
+        text = response.read().decode('utf-8')
     
     # Extract words using regex (sequences of alphanumeric characters)
     words = re.findall(r'[a-zA-Z0-9]+', text)
@@ -18,7 +18,10 @@
     most_common = word_counts.most_common(10)
     
     # Extract words and their counts for plotting
-    words_list, counts_list = zip(*most_common) if most_common else ([], [])
+    if most_common:
+        words_list, counts_list = zip(*most_common)
+    else:
+        words_list, counts_list = [], []
     
     # Create bar chart
     fig, ax = plt.subplots(figsize=(10, 6))
```


#### Negative Cases (`Pass -> Fail`, Over-Review Regression)

##### Task `BigCodeBench/1053` (`Pass->Fail`)

- **Predicted Risk Score**: `0.558` | **Tokens**: `T0=1060`, `T1=3539`
- **5 Static Risk Features (C0)**: `CC=9`, `LOC=44`, `AST_Depth=2`, `Ext_APIs=16`, `Ruff_Warn=4` (`B905,B007,B905,B904`)


**C1 Regression Traceback (tail):**
```text
__test__.TestCases.test_empty_file:
Traceback (most recent call last):
  File "D:\adaptive-code-review\.venv\Lib\unittest\mock.py", line 1378, in patched
    return func(*newargs, **newkeywargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "__test__.py", line 141, in test_empty_file
AssertionError: <Axes: title={'center': 'Top 10 Most Common Words'}, xlabel='Words', ylabel='Frequency'> is not None
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/1053 (C0: qwen)
+++ BigCodeBench/1053 (C1: qwen_by_deepseek)
@@ -21,6 +21,25 @@
         
         # Join all text into one string for vectorization
         combined_text = ' '.join(text_data)
+        
+        # Handle empty text data
+        if not combined_text.strip():
+            # Create empty plot
+            fig, ax = plt.subplots(figsize=(10, 6))
+            ax.set_xlabel('Words')
+            ax.set_ylabel('Frequency')
+            ax.set_title('Top 10 Most Common Words')
+            ax.text(0.5, 0.5, 'No text data available', 
+                   horizontalalignment='center', verticalalignment='center',
+                   transform=ax.transAxes)
+            plt.tight_layout()
+            
+            if save_path:
+                plt.savefig(save_path)
+                plt.close()
+                return None
+            else:
+                return ax
         
         # Create CountVectorizer with custom stop words
         vectorizer = CountVectorizer(stop_words=STOP_WORDS, lowercase=True)
```


### Experiment: A2 Escalation: DeepSeek-V4-Pro (Fast → Think-Low) (`deepseek_thinklow`, n=148)


#### Positive Cases (`Fail -> Pass`, Top Risk Rescued)

##### Task `BigCodeBench/458` (`Fail->Pass`)

- **Predicted Risk Score**: `0.645` | **Tokens**: `T0=631`, `T1=9418`
- **5 Static Risk Features (C0)**: `CC=8`, `LOC=32`, `AST_Depth=3`, `Ext_APIs=8`, `Ruff_Warn=0` (`nan`)


**C0 Failure Traceback (tail):**
```text
l(
  File "D:\adaptive-code-review\.venv\Lib\site-packages\pandas\_testing\asserters.py", line 696, in assert_numpy_array_equal
    _raise(left, right, err_msg)
  File "D:\adaptive-code-review\.venv\Lib\site-packages\pandas\_testing\asserters.py", line 690, in _raise
    raise_assert_detail(obj, msg, left, right, index_values=index_values)
  File "D:\adaptive-code-review\.venv\Lib\site-packages\pandas\_testing\asserters.py", line 620, in raise_assert_detail
    raise AssertionError(msg)
AssertionError: DataFrame.iloc[:, 2] (column name="c") are different

DataFrame.iloc[:, 2] (column name="c") values are different (100.0 %)
[index]: [0, 1, 2]
[left]:  [10.0, 10.0, 10.0]
[right]: [10, 10, 10]
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/458 (C0: deepseek)
+++ BigCodeBench/458 (C1: deepseek_thinklow)
@@ -2,21 +2,9 @@
 import re
 import pandas as pd
 
+_NUMERIC_STRING_RE = re.compile(r"^\s*[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?\s*$")
+
 def task_func(json_str):
-    """
-    Load a JSON string into a dictionary, normalize the dictionary by doubling
-    numerical values, and then create a Pandas DataFrame from the dictionary.
-
-    Parameters
-    ----------
-    json_str : str
-        JSON string representing a flat dictionary.
-
-    Returns
-    -------
-    pd.DataFrame
-        DataFrame created from the normalized dictionary.
-    """
     if not json_str or not json_str.strip():
         return pd.DataFrame()
 
@@ -29,26 +17,25 @@
         return pd.DataFrame()
 
     def double_value(value):
+        if isinstance(value, bool):
+            return value
         if isinstance(value, (int, float)):
             return float(value * 2)
-        elif isinstance(value, list):
+        if isinstance(value, list):
             return [double_value(v) for v in value]
-        elif isinstance(value, str):
-            # Extract all numbers from the string using regex
-            numbers = re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", value)
-            if numbers:
-                # Double each number found and replace in the original string
-                for num in numbers:
-                    doubled = str(float(num) * 2)
-                    value = value.replace(num, doubled, 1)
+        if isinstance(value, str):
+            if _NUMERIC_STRING_RE.match(value):
+                return float(value.strip()) * 2
             return value
-        else:
-            return value
+        return value
 
     normalized_data = {key: double_value(value) for key, value in data.items()}
 
     try:
-        df = pd.DataFrame(normalized_data)
+        if any(isinstance(v, list) for v in normalized_data.values()):
+            df = pd.DataFrame(normalized_data)
+        else:
+            df = pd.DataFrame(normalized_data, index=[0])
     except Exception:
         return pd.DataFrame()
 
```

##### Task `BigCodeBench/526` (`Fail->Pass`)

- **Predicted Risk Score**: `0.477` | **Tokens**: `T0=401`, `T1=3252`
- **5 Static Risk Features (C0)**: `CC=8`, `LOC=23`, `AST_Depth=3`, `Ext_APIs=7`, `Ruff_Warn=0` (`nan`)


**C0 Failure Traceback (tail):**
```text
__test__.TestCases.test_case_3:
Traceback (most recent call last):
  File "__test__.py", line 69, in test_case_3
AssertionError: Lists differ: ['a'] != ['a', 'b']

Second list contains 1 additional elements.
First extra element 1:
'b'

- ['a']
+ ['a', 'b']
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/526 (C0: deepseek)
+++ BigCodeBench/526 (C1: deepseek_thinklow)
@@ -2,31 +2,39 @@
 import pandas as pd
 import numpy as np
 from collections import defaultdict
+
 
 def task_func(input_file="data.json"):
     # Load JSON data
     with open(input_file, 'r') as f:
         data = json.load(f)
 
-    # Collect numeric values for each key
-    values_dict = defaultdict(list)
+    # Collect all keys and numeric values for each key
+    numeric_values = defaultdict(list)
+    all_keys = set()
+
     for record in data:
         if isinstance(record, dict):
+            all_keys.update(record.keys())
             for key, value in record.items():
-                if isinstance(value, (int, float)) and not isinstance(value, bool):
-                    values_dict[key].append(value)
+                if (
+                    isinstance(value, (int, float))
+                    and not isinstance(value, bool)
+                    and np.isfinite(value)
+                ):
+                    numeric_values[key].append(value)
 
-    # Compute mean and median for each key
+    # Compute mean and median for every key, using NaN when no valid values exist
     results = {}
-    for key, values in values_dict.items():
-        if values:  # Only include keys with at least one numeric value
-            results[key] = {
-                'mean': float(np.mean(values)),
-                'median': float(np.median(values))
-            }
+    for key in all_keys:
+        values = numeric_values.get(key, [])
+        results[key] = {
+            'mean': float(np.mean(values)) if values else np.nan,
+            'median': float(np.median(values)) if values else np.nan
+        }
 
-    # Convert to DataFrame and sort by index
-    df = pd.DataFrame.from_dict(results, orient='index')
+    # Convert to DataFrame with required columns and sorted index
+    df = pd.DataFrame.from_dict(results, orient='index', columns=['mean', 'median'])
     df = df.sort_index()
 
     return df
```


#### Negative Cases (`Pass -> Fail`, Over-Review Regression)

##### Task `BigCodeBench/1006` (`Pass->Fail`)

- **Predicted Risk Score**: `0.558` | **Tokens**: `T0=752`, `T1=9296`
- **5 Static Risk Features (C0)**: `CC=7`, `LOC=26`, `AST_Depth=3`, `Ext_APIs=10`, `Ruff_Warn=0` (`nan`)


**C1 Regression Traceback (tail):**
```text
__test__.TestCases.test_download_invald_zip_file:
Traceback (most recent call last):
  File "D:\adaptive-code-review\.venv\Lib\unittest\mock.py", line 1378, in patched
    return func(*newargs, **newkeywargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "__test__.py", line 94, in test_download_invald_zip_file
AssertionError: 'Error: The URL does not point to a ZIP file.' != 'Error: The downloaded file is not a valid ZIP file.'
- Error: The URL does not point to a ZIP file.
+ Error: The downloaded file is not a valid ZIP file.
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/1006 (C0: deepseek)
+++ BigCodeBench/1006 (C1: deepseek_thinklow)
@@ -14,33 +14,34 @@
         str: Path to the directory containing the extracted contents, or an error message.
     """
     try:
-        # Ensure the download directory exists
         os.makedirs(download_path, exist_ok=True)
 
-        # Download the file
-        response = requests.get(url, stream=True, timeout=30)
-        response.raise_for_status()  # Raise an exception for HTTP errors
+        with requests.get(url, stream=True, timeout=30) as response:
+            response.raise_for_status()
 
-        # Check content type
-        content_type = response.headers.get('Content-Type', '').lower()
-        if 'application/zip' not in content_type and not url.lower().endswith('.zip'):
-            return "Error: The URL does not point to a ZIP file."
+            content_type = response.headers.get('Content-Type', '').lower()
+            media_type = content_type.split(';', 1)[0].strip()
 
-        # Save the downloaded file
-        zip_file_path = os.path.join(download_path, 'downloaded_file.zip')
-        with open(zip_file_path, 'wb') as f:
-            for chunk in response.iter_content(chunk_size=8192):
-                f.write(chunk)
+            if media_type != 'application/zip':
+                return "Error: The URL does not point to a ZIP file."
 
-        # Try to extract the ZIP file
+            zip_file_path = os.path.join(download_path, 'downloaded_file.zip')
+            with open(zip_file_path, 'wb') as f:
+                for chunk in response.iter_content(chunk_size=8192):
+                    if chunk:
+                        f.write(chunk)
+
         try:
             with ZipFile(zip_file_path, 'r') as zip_ref:
                 zip_ref.extractall(download_path)
         except BadZipFile:
             return "Error: The downloaded file is not a valid ZIP file."
-
-        # Clean up the ZIP file after extraction
-        os.remove(zip_file_path)
+        finally:
+            if os.path.exists(zip_file_path):
+                try:
+                    os.remove(zip_file_path)
+                except OSError:
+                    pass
 
         return download_path
 
```

##### Task `BigCodeBench/1013` (`Pass->Fail`)

- **Predicted Risk Score**: `0.605` | **Tokens**: `T0=509`, `T1=12845`
- **5 Static Risk Features (C0)**: `CC=3`, `LOC=23`, `AST_Depth=2`, `Ext_APIs=8`, `Ruff_Warn=0` (`nan`)


**C1 Regression Traceback (tail):**
```text
plicate_links:
Traceback (most recent call last):
  File "D:\adaptive-code-review\.venv\Lib\unittest\mock.py", line 1378, in patched
    return func(*newargs, **newkeywargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "__test__.py", line 77, in test_duplicate_links
  File "__test__.py", line 26, in task_func
  File "D:\adaptive-code-review\.venv\Lib\urllib\parse.py", line 563, in urljoin
    base, url, _coerce_result = _coerce_args(base, url)
                                ^^^^^^^^^^^^^^^^^^^^^^^
  File "D:\adaptive-code-review\.venv\Lib\urllib\parse.py", line 130, in _coerce_args
    raise TypeError("Cannot mix str and non-str arguments")
TypeError: Cannot mix str and non-str arguments
```


**Unified Code Diff (`C0 -> C1`):**
```diff
--- BigCodeBench/1013 (C0: deepseek)
+++ BigCodeBench/1013 (C1: deepseek_thinklow)
@@ -8,35 +8,25 @@
     base_url: str = "https://www.example.com",
     csv_file: str = "scraped_data.csv",
 ) -> int:
-    """
-    Scrapes a webpage for all hyperlinks and saves them as absolute URLs to a CSV file.
+    response = requests.get(url)
+    response.raise_for_status()
 
-    Args:
-        url (str): The URL of the webpage to scrape.
-        base_url (str): The base URL to resolve relative links against.
-        csv_file (str): The path to the output CSV file.
-
-    Returns:
-        int: The number of unique absolute links scraped from the webpage.
-    """
-    # Fetch the webpage content
-    response = requests.get(url)
-    response.raise_for_status()  # Raise an exception for HTTP errors
-
-    # Parse the HTML content
     soup = BeautifulSoup(response.text, "html.parser")
 
-    # Extract all hyperlinks and convert them to absolute URLs
+    # Use the final page URL as the default base for relative links.
+    # If a non-default base_url is supplied, respect it explicitly.
+    if base_url == "https://www.example.com":
+        base_url = response.url
+
     absolute_links = set()
     for a_tag in soup.find_all("a", href=True):
-        href = a_tag["href"]
-        absolute_url = urljoin(base_url, href)
-        absolute_links.add(absolute_url)
+        href = a_tag.get("href", "").strip()
+        if not href:
+            continue
+        absolute_links.add(urljoin(base_url, href))
 
-    # Write unique absolute links to CSV file
     with open(csv_file, "w", newline="", encoding="utf-8") as f:
         writer = csv.writer(f)
-        writer.writerow(["url"])  # Header row
         for link in sorted(absolute_links):
             writer.writerow([link])
 
```
