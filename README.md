### Run web view

```bash
streamlit run app.py
```

### Run admin view

```bash
streamlit run admin.py
```

### Supporting version2/ as another top-level folder
```bash
# pwd should be amateur-chatbot/
export PYTHONPATH="${PYTHONPATH}:$(pwd)/version2"
```

### For version3
```bash
# First, run the BE service with:
cd version3/
python app.py 

# Then, run the FE with:
streamlit run app.py
```
