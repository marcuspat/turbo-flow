// The workflow publishes one exact archive and reads it back anonymously.
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { appendFileSync, readFileSync, renameSync } from 'node:fs'
import { join } from 'node:path'
import { setTimeout as delay } from 'node:timers/promises'

const registry = 'https://registry.npmjs.org/turbo-flow'
const stable = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/
const integrity = bytes => 'sha512-' + createHash('sha512').update(bytes).digest('base64')

export function releaseVersion(pkg, tag, citation) {
  if (pkg.name !== 'turbo-flow' || typeof pkg.version !== 'string' ||
      !stable.test(pkg.version) || tag !== 'v' + pkg.version ||
      !citation.split(/\r?\n/).includes('version: "' + pkg.version + '"')) {
    throw new Error('Expected turbo-flow with matching stable tag, package.json and CITATION.cff')
  }
  return pkg.version
}

export function shouldPublish(metadata, version, digest) {
  const latest = metadata['dist-tags']?.latest
  if (metadata.name !== 'turbo-flow' || !stable.test(latest) ||
      metadata.versions?.[latest]?.version !== latest) {
    throw new Error('Incomplete npm package metadata')
  }
  if (Object.hasOwn(metadata.versions, version)) {
    if (metadata.versions[version]?.dist?.integrity !== digest) {
      throw new Error('Version already exists with different or missing integrity')
    }
    return false
  }
  if (version.localeCompare(latest, 'en', { numeric: true }) <= 0) {
    throw new Error('Refusing to publish an older version as latest')
  }
  return true
}

async function get(url) {
  const response = await fetch(url, { redirect: 'error', signal: AbortSignal.timeout(15000) })
  if (!response.ok) throw new Error('npm registry returned HTTP ' + response.status)
  return response
}

export async function verifyRelease(version, digest, request = get) {
  const latest = await (await request(registry + '/latest')).json()
  const url = registry + '/-/turbo-flow-' + version + '.tgz'
  if (latest.name !== 'turbo-flow' || latest.version !== version ||
      latest.dist?.integrity !== digest || latest.dist?.tarball !== url) {
    throw new Error('npm latest does not yet match the checked tarball')
  }
  const bytes = Buffer.from(await (await request(url)).arrayBuffer())
  if (integrity(bytes) !== digest) {
    throw new Error('Public npm tarball integrity mismatch')
  }
}

async function main() {
  const version = releaseVersion(JSON.parse(readFileSync('package.json')), process.env.GITHUB_REF_NAME,
    readFileSync('CITATION.cff', 'utf8'))
  const dir = process.env.RUNNER_TEMP
  const archive = join(dir, 'turbo-flow.tgz')
  if (process.argv[2] === 'prepare') {
    const [pack] = JSON.parse(execFileSync('npm', ['pack', '--json', '--ignore-scripts', '--pack-destination', dir]))
    if (pack.name !== 'turbo-flow' || pack.version !== version || pack.filename !== 'turbo-flow-' + version + '.tgz') {
      throw new Error('Unexpected npm archive identity')
    }
    renameSync(join(dir, pack.filename), archive)
    const digest = integrity(readFileSync(archive))
    if (digest !== pack.integrity) throw new Error('Local npm archive integrity mismatch')
    // Only a valid package listing can establish absence. Never interpret a failed GET as permission to publish.
    const metadata = await (await get(registry)).json()
    const publish = shouldPublish(metadata, version, digest)
    console.log('turbo-flow@' + version, digest, publish ? 'ready to publish' : 'already published, unchanged')
    const verify = publish || metadata['dist-tags'].latest === version
    appendFileSync(process.env.GITHUB_OUTPUT, `publish=${publish}\nverify=${verify}\n`)
    return
  }
  if (process.argv[2] !== 'verify') throw new Error('Expected prepare or verify')
  const digest = integrity(readFileSync(archive))
  const deadline = Date.now() + 12 * 60 * 1000
  for (;;) {
    try {
      await verifyRelease(version, digest)
      console.log('Verified public npm latest and archive for turbo-flow@' + version)
      return
    } catch (error) {
      if (Date.now() >= deadline) throw error
      console.log(error.message, 'Retrying read only in 20 seconds')
      await delay(20000)
    }
  }
}

if (import.meta.main) await main()
