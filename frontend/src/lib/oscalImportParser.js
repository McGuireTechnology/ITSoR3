import { load as parseYaml } from 'js-yaml'
import { XMLParser } from 'fast-xml-parser'

function stripBom(text) {
  if (!text) {
    return ''
  }
  return text.charCodeAt(0) === 0xfeff ? text.slice(1) : text
}

function ensureObject(parsed) {
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new Error('Imported OSCAL content must be an object at the root')
  }
  return parsed
}

function parseAsJson(text) {
  return ensureObject(JSON.parse(text))
}

function parseAsYaml(text) {
  return ensureObject(parseYaml(text, { json: true }))
}

function parseAsXml(text) {
  const parser = new XMLParser({
    ignoreAttributes: false,
    attributeNamePrefix: '@_',
    trimValues: true,
    parseTagValue: true,
    parseAttributeValue: true,
  })
  return ensureObject(parser.parse(text))
}

function detectFormat(fileName, text) {
  const normalizedName = String(fileName || '').toLowerCase()
  if (normalizedName.endsWith('.json') || normalizedName.endsWith('.oscal')) {
    return 'json'
  }
  if (normalizedName.endsWith('.yaml') || normalizedName.endsWith('.yml')) {
    return 'yaml'
  }
  if (normalizedName.endsWith('.xml')) {
    return 'xml'
  }

  const trimmed = text.trimStart()
  if (trimmed.startsWith('{')) {
    return 'json'
  }
  if (trimmed.startsWith('<')) {
    return 'xml'
  }
  return 'yaml'
}

export function parseOscalImportText({ fileName, text }) {
  const safeText = stripBom(String(text || ''))
  const format = detectFormat(fileName, safeText)

  try {
    if (format === 'json') {
      return parseAsJson(safeText)
    }
    if (format === 'xml') {
      return parseAsXml(safeText)
    }
    return parseAsYaml(safeText)
  } catch (error) {
    const message = String(error?.message || error)
    throw new Error(`Unable to parse OSCAL ${format.toUpperCase()} file: ${message}`)
  }
}
