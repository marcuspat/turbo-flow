import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { releaseVersion, shouldPublish, verifyRelease } from '../.github/scripts/npm-release.mjs'

const name = 'turbo-flow'
const version = '5.10.0'
const digest = 'sha512-' + createHash('sha512').update('test').digest('base64')
const url = 'https://registry.npmjs.org/turbo-flow/-/turbo-flow-5.10.0.tgz'
const metadata = {
  name, 'dist-tags': { latest: '5.9.0' },
  versions: { '5.9.0': { version: '5.9.0' } }
}

test('tag, package, and citation must identify the same stable version', () => {
  const check = (tag, pkg = { name, version }, citation = 'version: "5.10.0"') =>
    releaseVersion(pkg, tag, citation)
  assert.equal(check('v5.10.0'), version)
  assert.throws(() => check('v5.10.1'))
  assert.throws(() => check('v5.10.0', { name: 'other', version }))
  assert.throws(() => check('v5.10.0', undefined, 'version: "5.9.0"'))
  for (const bad of ['1.0.0-rc.1', '05.0.0', '1.0', 'x']) {
    assert.throws(() => check('v' + bad, { name, version: bad }, 'version: "' + bad + '"'))
  }
})

test('only publish absent, newer versions from valid metadata', () => {
  assert.equal(shouldPublish(metadata, version, digest), true)
  assert.throws(() => shouldPublish(metadata, '5.8.0', digest))
  assert.throws(() => shouldPublish({}, version, digest))
  assert.throws(() => shouldPublish({ ...metadata, versions: {} }, version, digest))
  const published = structuredClone(metadata)
  published.versions[version] = { version, dist: { integrity: digest } }
  assert.equal(shouldPublish(published, version, digest), false)
  assert.throws(() => shouldPublish(published, version, 'changed'))
})

test('verify both public metadata and the bytes fetched from the expected registry', async () => {
  const check = (bytes, tarball = url, latest = version) =>
    verifyRelease(version, digest, async path => {
      if (path === 'https://registry.npmjs.org/turbo-flow/latest') {
        return Response.json({ name, version: latest, dist: { integrity: digest, tarball } })
      }
      assert.equal(path, url)
      return new Response(bytes)
    })
  await check('test')
  await assert.rejects(check('tampered'), /integrity mismatch/)
  await assert.rejects(check('test', 'https://example.invalid/'), /latest/)
  await assert.rejects(check('test', url, '5.9.0'), /latest/)
})
