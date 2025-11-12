/**
 * Message formatting utilities
 */

import type { QueryResponse } from '../types'

export const formatQueryError = (response: QueryResponse): string => {
  const errorType = response.error
  let errorContent = ''

  if (errorType === 'query_refused') {
    errorContent = `🚫 Requête refusée\n\n${response.message}`
    if (response.suggestion) {
      errorContent += `\n\n💡 ${response.suggestion}`
    }
  } else if (errorType === 'missing_columns') {
    errorContent = `❌ Colonnes inexistantes\n\n${response.message}`
    if (response.suggestion) {
      errorContent += `\n\n💡 ${response.suggestion}`
    }
    if (response.generated_code) {
      errorContent += `\n\nCode généré :\n\`\`\`python\n${response.generated_code}\n\`\`\``
    }
  } else {
    errorContent = `❌ ${response.message}`
    if (response.suggestion) {
      errorContent += `\n\n💡 ${response.suggestion}`
    }
    if (response.generated_code) {
      errorContent += `\n\nCode généré :\n\`\`\`python\n${response.generated_code}\n\`\`\``
    }
  }

  return errorContent
}

export const formatQuerySuccess = (response: QueryResponse): string => {
  // Detect if it's a count result (1 row, 1 column "count")
  const isCountResult =
    response.total_rows === 1 &&
    response.columns &&
    response.columns.length === 1 &&
    response.columns[0] === 'count' &&
    response.data &&
    response.data.length > 0 &&
    response.data[0].hasOwnProperty('count')

  let resultContent = ''
  if (isCountResult) {
    // Display the count value
    const countValue = response.data![0].count
    resultContent = `✅ Résultat : ${countValue} ligne(s)\n\n`
  } else {
    // Display the number of rows normally
    const limitedText = response.limited ? ' (limité à 1000 lignes)' : ''
    resultContent = `✅ Résultat : ${response.total_rows} ligne(s)${limitedText}\n\n`
  }

  resultContent += `Code Polars généré :\n\`\`\`python\n${response.polars_code}\n\`\`\`\n\n`
  resultContent += `Colonnes : ${response.columns?.join(', ')}`

  return resultContent
}

export default {
  formatQueryError,
  formatQuerySuccess,
}
