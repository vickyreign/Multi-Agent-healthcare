import React from 'react';
import ReactMarkdown from 'react-markdown';

export default function MarkdownBlock({ content }) {
  return (
    <div className="prose-health break-words">
      <ReactMarkdown>{content || ''}</ReactMarkdown>
    </div>
  );
}
