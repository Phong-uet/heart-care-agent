import { safeUrl } from '../lib/labels.js'

export default function Citations({ citations }) {
  if (!citations || citations.length === 0) return null
  return (
    <ul className="sources">
      {citations.map((c) => {
        const url = safeUrl(c.source_url)
        return (
          <li key={c.index}>
            [{c.index}]{' '}
            {url ? (
              <a href={url} target="_blank" rel="noopener noreferrer">
                {c.document_title}
              </a>
            ) : (
              c.document_title
            )}{' '}
            — {c.source_name}
          </li>
        )
      })}
    </ul>
  )
}