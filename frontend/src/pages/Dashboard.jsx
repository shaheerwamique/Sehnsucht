import React, {useState} from "react";
import axios from "axios";

export function Dashboard(){
  const [text, setText] = useState("");
  const [result, setResult] = useState(null);
  const submit = async () => {
    const resp = await axios.post('/api/analyze', {request_id: 'ui-1', request_text: text});
    setResult(resp.data);
  }
  return (
    <div style={{padding:20}}>
      <h2>Investigation Dashboard</h2>
      <textarea value={text} onChange={e=>setText(e.target.value)} rows={6} cols={80} />
      <br />
      <button onClick={submit}>Analyze</button>
      <pre>{result && JSON.stringify(result, null, 2)}</pre>
    </div>
  )
}
